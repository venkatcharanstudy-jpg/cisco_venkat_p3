"""A simple command-line calculator supporting addition, subtraction, multiplication and division."""


def add(a: float, b: float) -> float:
    return a + b


def subtract(a: float, b: float) -> float:
    return a - b


def multiply(a: float, b: float) -> float:
    return a * b


def divide(a: float, b: float) -> float:
    if b == 0:
        raise ZeroDivisionError("Cannot divide by zero.")
    return a / b


OPERATIONS = {
    "1": ("Addition", add),
    "2": ("Subtraction", subtract),
    "3": ("Multiplication", multiply),
    "4": ("Division", divide),
}


def _read_number(prompt: str) -> float:
    while True:
        raw = input(prompt).strip()
        try:
            return float(raw)
        except ValueError:
            print("Invalid number, please try again.")


def main() -> None:
    print("=== Python Calculator ===")
    while True:
        print("\nSelect an operation:")
        for key, (name, _) in OPERATIONS.items():
            print(f"  {key}. {name}")
        print("  q. Quit")

        choice = input("Enter choice: ").strip().lower()
        if choice == "q":
            print("Goodbye!")
            break
        if choice not in OPERATIONS:
            print("Invalid choice, please try again.")
            continue

        name, operation = OPERATIONS[choice]
        a = _read_number("Enter first number: ")
        b = _read_number("Enter second number: ")
        try:
            result = operation(a, b)
        except ZeroDivisionError as error:
            print(f"Error: {error}")
        else:
            print(f"{name} result: {result}")


if __name__ == "__main__":
    main()
