import math
import unittest

from calculator import add, divide, multiply, subtract


class TestAdd(unittest.TestCase):
    def test_positive_numbers(self):
        self.assertEqual(add(2, 3), 5)

    def test_negative_numbers(self):
        self.assertEqual(add(-2, -3), -5)

    def test_mixed_with_floats(self):
        self.assertAlmostEqual(add(0.1, 0.2), 0.3)

    def test_zero_plus_zero(self):
        self.assertEqual(add(0, 0), 0)

    def test_number_plus_its_negative_is_zero(self):
        self.assertEqual(add(42, -42), 0)

    def test_adding_zero_keeps_value(self):
        self.assertEqual(add(9, 0), 9)

    def test_very_large_numbers(self):
        self.assertEqual(add(10**18, 10**18), 2 * 10**18)

    def test_overflow_to_infinity(self):
        self.assertEqual(add(1e308, 1e308), float("inf"))

    def test_tiny_float_precision_is_lost(self):
        self.assertEqual(add(1e16, 1.0), 1e16)


class TestSubtract(unittest.TestCase):
    def test_positive_numbers(self):
        self.assertEqual(subtract(10, 4), 6)

    def test_result_negative(self):
        self.assertEqual(subtract(4, 10), -6)

    def test_subtract_zero(self):
        self.assertEqual(subtract(7, 0), 7)

    def test_subtract_from_zero(self):
        self.assertEqual(subtract(0, 5), -5)

    def test_subtract_itself_is_zero(self):
        self.assertEqual(subtract(8, 8), 0)

    def test_both_negative(self):
        self.assertEqual(subtract(-5, -8), 3)

    def test_float_result(self):
        self.assertAlmostEqual(subtract(1.5, 0.25), 1.25)

    def test_very_large_numbers(self):
        self.assertEqual(subtract(10**18, 1), 10**18 - 1)


class TestMultiply(unittest.TestCase):
    def test_positive_numbers(self):
        self.assertEqual(multiply(3, 4), 12)

    def test_by_zero(self):
        self.assertEqual(multiply(5, 0), 0)

    def test_negative_times_negative(self):
        self.assertEqual(multiply(-2, -6), 12)

    def test_zero_times_zero(self):
        self.assertEqual(multiply(0, 0), 0)

    def test_by_one_keeps_value(self):
        self.assertEqual(multiply(7, 1), 7)

    def test_by_negative_one_negates(self):
        self.assertEqual(multiply(-7, -1), 7)
        self.assertEqual(multiply(7, -1), -7)

    def test_positive_times_negative(self):
        self.assertEqual(multiply(4, -3), -12)

    def test_fractional_operands(self):
        self.assertAlmostEqual(multiply(0.5, 0.5), 0.25)

    def test_overflow_to_infinity(self):
        self.assertEqual(multiply(1e200, 1e200), float("inf"))


class TestDivide(unittest.TestCase):
    def test_exact_division(self):
        self.assertEqual(divide(10, 2), 5)

    def test_fractional_result(self):
        self.assertAlmostEqual(divide(7, 2), 3.5)

    def test_negative_division(self):
        self.assertEqual(divide(-9, 3), -3)

    def test_divide_by_zero_raises(self):
        with self.assertRaises(ZeroDivisionError):
            divide(1, 0)

    def test_divide_by_zero_error_message(self):
        with self.assertRaisesRegex(ZeroDivisionError, "Cannot divide by zero."):
            divide(5, 0)

    def test_zero_divided_by_zero_raises(self):
        with self.assertRaises(ZeroDivisionError):
            divide(0, 0)

    def test_divide_by_negative_zero_raises(self):
        with self.assertRaises(ZeroDivisionError):
            divide(5, -0.0)

    def test_zero_numerator(self):
        self.assertEqual(divide(0, 5), 0)

    def test_negative_divisor(self):
        self.assertEqual(divide(10, -4), -2.5)

    def test_both_negative(self):
        self.assertEqual(divide(-10, -4), 2.5)

    def test_result_is_float(self):
        self.assertIsInstance(divide(10, 2), float)

    def test_non_terminating_result(self):
        self.assertAlmostEqual(divide(1, 3), 0.3333333333)

    def test_float_divisor(self):
        self.assertEqual(divide(5, 0.5), 10)

    def test_very_small_divisor_gives_large_result(self):
        self.assertTrue(math.isclose(divide(1, 1e-300), 1e300, rel_tol=1e-9))


if __name__ == "__main__":
    unittest.main()
