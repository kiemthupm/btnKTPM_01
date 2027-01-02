<?php

namespace Tests\Regression;

use App\Contracts\CourseResultProvider;
use App\Models\CourseResult;
use App\Services\EloquentCourseResultProvider;
use App\Services\RegistrationEligibilityService;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\DB;
use PHPUnit\Framework\Attributes\DataProviderExternal;
use Tests\TestCase;

final class RegistrationEligibilityEloquentTest extends TestCase
{
    protected function setUp(): void
    {
        parent::setUp();

        if (! extension_loaded('pdo_sqlite')) {
            $this->markTestSkipped('Cần bật pdo_sqlite trong PHP CLI để chạy nhóm này.');
        }

        // Mỗi ca dùng một kết nối riêng trong RAM, không chạy migration trên MySQL.
        config([
            'database.connections.elig_memory' => [
                'driver' => 'sqlite',
                'database' => ':memory:',
                'prefix' => '',
            ],
        ]);
        DB::setDefaultConnection('elig_memory');
        $db = DB::connection('elig_memory');
        $this->assertSame('sqlite', $db->getDriverName());
        $this->assertSame(':memory:', $db->getDatabaseName());
        $this->assertSame($db, (new CourseResult())->getConnection());

        // Chỉ tạo bảng phục vụ truy vấn của EloquentCourseResultProvider.
        $db->getSchemaBuilder()->create('course_results', function (Blueprint $table) {
            $table->id();
            $table->unsignedBigInteger('student_id');
            $table->unsignedBigInteger('course_id');
            $table->string('result', 20);
            $table->unique(['student_id', 'course_id']);
        });
    }

    // Dùng lại 18 bộ dữ liệu và kết quả mong đợi của bản Stub.
    #[DataProviderExternal(RegistrationEligibilityServiceTest::class, 'cases')]
    public function test_registration_with_eloquent(
        int $studentId, int $current, int $requested, array $registered,
        array $candidate, array $required, array $passed,
        ?string $expectedCode, ?int $expectedTotal
    ): void {
        $db = DB::connection('elig_memory');
        foreach (array_unique($passed) as $courseId) {
            $db->table('course_results')->insert([
                'student_id' => $studentId,
                'course_id' => $courseId,
                'result' => 'Passed',
            ]);
        }

        // Kết quả của sinh viên khác không được tính cho sinh viên đang xét.
        $db->table('course_results')->insert([
            'student_id' => 999,
            'course_id' => 102,
            'result' => 'Passed',
        ]);

        $this->assertInstanceOf(
            EloquentCourseResultProvider::class,
            $this->app->make(CourseResultProvider::class)
        );
        $service = $this->app->make(RegistrationEligibilityService::class);
        $db->enableQueryLog();
        $result = $service->evaluate(
            $studentId, $current, $requested, $registered, $candidate, $required
        );

        $this->assertSame($expectedCode === null, $result['allowed']);
        $this->assertArrayHasKey('code', $result);
        $this->assertSame($expectedCode, $result['code']);
        $this->assertIsString($result['message']);
        $this->assertNotSame('', trim($result['message']));
        $this->assertIsArray($result['details']);

        if ($expectedTotal !== null) {
            $this->assertSame($expectedTotal, $result['details']['total_credits']);
        }

        // TC_ELIG_018: kiểm tra tham số truy vấn thay cho thuộc tính của Stub.
        if ($studentId === 57) {
            $queries = array_filter($db->getQueryLog(), static fn (array $entry): bool =>
                str_contains($entry['query'], 'course_results')
            );
            $this->assertCount(1, $queries);
            $this->assertContains(57, array_values($queries)[0]['bindings']);
        }
    }
}
