import unittest
from calculator import calculator


class TestCalculator(unittest.TestCase):
    def test_addition(self):
        self.assertEqual(calculator('add', 2, 3), 5)

    def test_subtraction(self):
        self.assertEqual(calculator('subtract', 5, 3), 2)

    def test_multiplication(self):
        self.assertEqual(calculator('multiply', 4, 3), 12)

    def test_division(self):
        self.assertEqual(calculator('divide', 10, 2), 5)

    def test_division_by_zero(self):
        with self.assertRaises(ValueError):
            calculator('divide', 10, 0)

    def test_invalid_operation(self):
        with self.assertRaises(ValueError):
            calculator('power', 2, 3)
