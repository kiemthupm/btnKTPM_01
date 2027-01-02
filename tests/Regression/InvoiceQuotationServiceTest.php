<?php

namespace Tests\Regression;

use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;
use App\Services\InvoiceQuotationService;
use App\Services\InstallmentCalculator;
use App\Services\TuitionCalculator;
use InvalidArgumentException;

final class InvoiceQuotationServiceTest extends TestCase
{
    public static function cases(): array
    {
        // Tham số quote(), học phí gốc, số dư, số phải đóng, các đợt.
        // null ở kết quả nghĩa là phải phát sinh ngoại lệ.
        return [
            // Dùng số dư và số đợt mặc định.
            'TC_QUOTE_001' => [[3], 1350000, 0, 1350000, [1350000]],
            // Trừ số dư trước khi chia đều ba đợt.
            'TC_QUOTE_002' => [[4, 300000, 3], 1800000, 300000, 1500000, [500000, 500000, 500000]],
            // Phân bổ hai đồng dư vào hai đợt đầu.
            'TC_QUOTE_003' => [[1, 1, 3], 450000, 1, 449999, [150000, 150000, 149999]],
            // Còn một đồng phải đóng cho ba đợt.
            'TC_QUOTE_004' => [[2, 899999, 3], 900000, 899999, 1, [1, 0, 0]],
            // Số dư vừa đủ trả học phí.
            'TC_QUOTE_005' => [[2, 900000, 2], 900000, 900000, 0, [0, 0]],
            // Số dư vượt học phí một đồng.
            'TC_QUOTE_006' => [[2, 900001, 2], 900000, 900001, 0, [0, 0]],
            // Không đăng ký tín chỉ nào.
            'TC_QUOTE_007' => [[0, 0, 1], 0, 0, 0, [0]],
            // Quy số tín chỉ âm về 0.
            'TC_QUOTE_008' => [[-1, 0, 2], 0, 0, 0, [0, 0]],
            // Quy số dư âm về 0.
            'TC_QUOTE_009' => [[3, -1, 2], 1350000, 0, 1350000, [675000, 675000]],
            // Chấp nhận tối đa 12 đợt.
            'TC_QUOTE_010' => [[4, 0, 12], 1800000, 0, 1800000, [150000, 150000, 150000, 150000, 150000, 150000, 150000, 150000, 150000, 150000, 150000, 150000]],
            // Từ chối 0 đợt.
            'TC_QUOTE_011' => [[3, 0, 0], null, null, null, null],
            // Từ chối 13 đợt.
            'TC_QUOTE_012' => [[3, 0, 13], null, null, null, null],
            // Khấu trừ số dư lẻ và chia phần dư đúng thứ tự.
            'TC_QUOTE_013' => [[5, 123457, 4], 2250000, 123457, 2126543, [531636, 531636, 531636, 531635]],
            // Khấu trừ số dư khi thanh toán một lần.
            'TC_QUOTE_014' => [[1, 10000, 1], 450000, 10000, 440000, [440000]],
        ];
    }

    #[DataProvider('cases')]
    public function test_invoice_quotation(
        array $arguments, ?int $base, ?int $balance, ?int $total, ?array $installments
    ): void {
        $service = new InvoiceQuotationService(
            new TuitionCalculator(),
            new InstallmentCalculator()
        );

        if ($installments === null) {
            $this->expectException(InvalidArgumentException::class);
            $service->quote(...$arguments);
            return;
        }

        $result = $service->quote(...$arguments);
        $this->assertSame($base, $result['base']);
        $this->assertSame($balance, $result['creditBalance']);
        $this->assertSame($total, $result['total']);
        $this->assertSame($installments, $result['installments']);
        $this->assertSame($result['total'], array_sum($result['installments']));
    }
}
