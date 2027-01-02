<?php

namespace Tests\Regression;

use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;
use App\Services\CreditLoadPolicy;
use App\Services\PrerequisiteChecker;
use App\Services\RegistrationEligibilityService;
use App\Services\ScheduleConflictChecker;
use Tests\Support\Stubs\CourseResultProviderStub;

final class RegistrationEligibilityServiceTest extends TestCase
{
    public static function cases(): array
    {
        $morning = ['weekday' => 2, 'start_time' => '08:00', 'end_time' => '10:00'];
        $afternoon = ['weekday' => 2, 'start_time' => '13:00', 'end_time' => '15:00'];
        $adjacent = ['weekday' => 2, 'start_time' => '10:00', 'end_time' => '12:00'];
        $overlap = ['weekday' => 2, 'start_time' => '09:00', 'end_time' => '11:00'];
        $inside = ['weekday' => 2, 'start_time' => '08:30', 'end_time' => '09:30'];
        $tuesday = ['weekday' => 3, 'start_time' => '08:00', 'end_time' => '10:00'];

        // SV, tín chỉ cũ, tín chỉ mới, lịch cũ, lớp mới, môn cần, môn đạt, mã lỗi, tổng nếu được phép.
        return [
            // Cho phép khi đã đạt cả hai môn tiên quyết.
            'TC_ELIG_001' => [1, 12, 3, [$morning], $afternoon, [101, 102], [101, 102], null, 15],
            // Từ chối khi còn thiếu môn 102.
            'TC_ELIG_002' => [1, 12, 3, [$morning], $afternoon, [101, 102], [101], 'REG_PREREQUISITE', null],
            // Từ chối khi chưa đạt môn nào.
            'TC_ELIG_003' => [1, 12, 3, [$morning], $afternoon, [101, 102], [], 'REG_PREREQUISITE', null],
            // Cho phép đăng ký môn không có tiên quyết khi lịch trống.
            'TC_ELIG_004' => [1, 0, 3, [], $afternoon, [], [], null, 3],
            // Chấp nhận tổng 29 tín chỉ.
            'TC_ELIG_005' => [1, 26, 3, [$morning], $afternoon, [101, 102], [101, 102], null, 29],
            // Chấp nhận đúng 30 tín chỉ.
            'TC_ELIG_006' => [1, 27, 3, [$morning], $afternoon, [101, 102], [101, 102], null, 30],
            // Từ chối tổng 31 tín chỉ.
            'TC_ELIG_007' => [1, 28, 3, [$morning], $afternoon, [101, 102], [101, 102], 'REG_CREDIT_LIMIT', null],
            // Từ chối số tín chỉ hiện có âm.
            'TC_ELIG_008' => [1, -1, 3, [$morning], $afternoon, [101, 102], [101, 102], 'REG_CREDIT_INPUT', null],
            // Từ chối khi đăng ký thêm 0 tín chỉ.
            'TC_ELIG_009' => [1, 12, 0, [$morning], $afternoon, [101, 102], [101, 102], 'REG_CREDIT_INPUT', null],
            // Cho phép đăng ký tín chỉ đầu tiên.
            'TC_ELIG_010' => [1, 0, 1, [], $afternoon, [101, 102], [101, 102], null, 1],
            // Hai lớp liền giờ được phép đăng ký.
            'TC_ELIG_011' => [1, 12, 3, [$morning], $adjacent, [101, 102], [101, 102], null, 15],
            // Từ chối khi hai lớp giao nhau một phần.
            'TC_ELIG_012' => [1, 12, 3, [$morning], $overlap, [101, 102], [101, 102], 'REG_SCHEDULE_CONFLICT', null],
            // Cho phép hai lớp cùng giờ khác ngày.
            'TC_ELIG_013' => [1, 12, 3, [$morning], $tuesday, [101, 102], [101, 102], null, 15],
            // Từ chối lớp nằm trọn trong giờ đã học.
            'TC_ELIG_014' => [1, 12, 3, [$morning], $inside, [101, 102], [101, 102], 'REG_SCHEDULE_CONFLICT', null],
            // Ưu tiên lỗi vượt tín chỉ khi lịch trùng và thiếu tiên quyết.
            'TC_ELIG_015' => [1, 28, 3, [$morning], $overlap, [101, 102], [], 'REG_CREDIT_LIMIT', null],
            // Ưu tiên lỗi trùng lịch khi cũng thiếu tiên quyết.
            'TC_ELIG_016' => [1, 12, 3, [$morning], $overlap, [101, 102], [], 'REG_SCHEDULE_CONFLICT', null],
            // Chỉ xét một lần khi mã tiên quyết lặp lại.
            'TC_ELIG_017' => [1, 12, 3, [$morning], $afternoon, [101, 101], [101], null, 15],
            // Xác minh service hỏi kết quả đúng sinh viên.
            'TC_ELIG_018' => [57, 12, 3, [$morning], $afternoon, [102], [102], null, 15],
        ];
    }

    #[DataProvider('cases')]
    public function test_registration_eligibility(
        int $studentId, int $current, int $requested, array $registered,
        array $candidate, array $required, array $passed,
        ?string $expectedCode, ?int $expectedTotal
    ): void {
        $stub = $passed === []
            ? CourseResultProviderStub::none()
            : CourseResultProviderStub::passed(...$passed);

        $service = new RegistrationEligibilityService(
            new CreditLoadPolicy(),
            new ScheduleConflictChecker(),
            new PrerequisiteChecker(),
            $stub
        );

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

        // TC_ELIG_018 kiểm tra mã sinh viên được hỏi qua stub.
        if ($studentId === 57) {
            $this->assertSame([57], $stub->requestedStudentIds);
        }
    }
}
