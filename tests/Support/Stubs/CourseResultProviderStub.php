<?php

namespace Tests\Support\Stubs;

use App\Contracts\CourseResultProvider;

/**
 * Stub kết quả học tập dùng cho integration test.
 *
 * Thay cho module kết quả học tập thật: không đọc database, chỉ trả về
 * danh sách mã học phần "đã đạt" do test khai báo.
 *
 * Cách dùng:
 *   new CourseResultProviderStub([101, 102, 103]);            // mọi sinh viên đã đạt 101, 102, 103
 *   CourseResultProviderStub::passed(101, 102);                // viết gọn
 *   CourseResultProviderStub::none();                          // chưa đạt môn nào
 *   new CourseResultProviderStub([], [7 => [101], 8 => []]);   // khai báo riêng từng sinh viên
 *
 * Sau khi chạy, $stub->requestedStudentIds cho biết service đã hỏi kết quả của những sinh viên nào.
 */
class CourseResultProviderStub implements CourseResultProvider
{
    /** @var array<int, int> Danh sách đã đạt áp dụng cho mọi sinh viên không có khai báo riêng. */
    private array $passedCourseIds;

    /** @var array<int, array<int, int>> Danh sách đã đạt của từng sinh viên: [studentId => [mã học phần]]. */
    private array $passedByStudent;

    /** @var array<int, int> Các studentId mà service đã truyền vào passedCourseIds(), theo thứ tự gọi. */
    public array $requestedStudentIds = [];

    /**
     * @param array<int, int> $passedCourseIds
     * @param array<int, array<int, int>> $passedByStudent
     */
    public function __construct(array $passedCourseIds = [], array $passedByStudent = [])
    {
        $this->passedCourseIds = array_values($passedCourseIds);
        $this->passedByStudent = $passedByStudent;
    }

    /** Stub: mọi sinh viên đã đạt các học phần được liệt kê. */
    public static function passed(int ...$courseIds): self
    {
        return new self($courseIds);
    }

    /** Stub: chưa đạt học phần nào. */
    public static function none(): self
    {
        return new self([]);
    }

    /** @return array<int, int> */
    public function passedCourseIds(int $studentId): array
    {
        $this->requestedStudentIds[] = $studentId;

        if (array_key_exists($studentId, $this->passedByStudent)) {
            return array_values($this->passedByStudent[$studentId]);
        }

        return $this->passedCourseIds;
    }
}
