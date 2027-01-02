from enum import IntEnum

MAX_TEAMS = 5

class Role(IntEnum):
    BOSS = 0
    EMPLOYEE = 1

class JoinStatus(IntEnum):
    REJECTED = 0
    ACCEPTED = 1
    PENDING = 2