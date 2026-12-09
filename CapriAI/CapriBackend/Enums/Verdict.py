from enum import Enum

class Verdict(str, Enum):
    PASS = "Pass"
    FAIL = "Fail"
    UNCERTAIN = "Uncertain"