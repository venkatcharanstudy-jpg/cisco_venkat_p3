class EmployeeNotFoundError(Exception):
    def __init__(self, eid: int) -> None:
        self.eid = eid
        super().__init__(f"Employee with eid {eid} was not found.")


class EmployeeAlreadyExistsError(Exception):
    def __init__(self, eid: int) -> None:
        self.eid = eid
        super().__init__(f"Employee with eid {eid} already exists.")