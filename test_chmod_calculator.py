#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import unittest

from chmod_calculator import (
    mode_to_octal,
    mode_to_symbolic,
    parse_octal_mode,
    parse_symbolic_mode,
)


class PermissionCalculatorTests(unittest.TestCase):
    def test_octal_to_symbolic(self):
        self.assertEqual("755", mode_to_octal(parse_octal_mode("755")))
        self.assertEqual("rwxr-xr-x", mode_to_symbolic(parse_octal_mode("755")))
        self.assertEqual("rw-r--r--", mode_to_symbolic(parse_octal_mode("644")))

    def test_symbolic_to_octal(self):
        self.assertEqual("755", mode_to_octal(parse_symbolic_mode("rwxr-xr-x")))
        self.assertEqual("644", mode_to_octal(parse_symbolic_mode("-rw-r--r--")))

    def test_special_bits(self):
        self.assertEqual("4755", mode_to_octal(parse_symbolic_mode("rwsr-xr-x")))
        self.assertEqual("2775", mode_to_octal(parse_symbolic_mode("rwxrwsr-x")))
        self.assertEqual("1777", mode_to_octal(parse_symbolic_mode("rwxrwxrwt")))
        self.assertEqual("rwSr--r--", mode_to_symbolic(parse_octal_mode("4644")))

    def test_invalid_input(self):
        self.assertRaises(ValueError, parse_octal_mode, "888")
        self.assertRaises(ValueError, parse_symbolic_mode, "rwx")


if __name__ == "__main__":
    unittest.main()
