def add(a, b):
    return a + b


def subtract(a, b):
    return a - b


def multiply(a, b):
    return a * b


def divide(a, b):
    if b == 0:
        raise ZeroDivisionError("Cannot divide by zero.")
    return a / b


def get_number(prompt):
    while True:
        value = input(prompt)
        try:
            return float(value)
        except ValueError:
            print("Please enter a valid number.")


def main():
    operations = {
        "1": ("Add", add),
        "2": ("Subtract", subtract),
        "3": ("Multiply", multiply),
        "4": ("Divide", divide),
    }

    print("Python Calculator")

    while True:
        print("\nChoose an operation:")
        for key, (name, _) in operations.items():
            print(f"{key}. {name}")
        print("5. Exit")

        choice = input("Enter your choice: ").strip()

        if choice == "5":
            print("Goodbye!")
            break

        operation = operations.get(choice)
        if operation is None:
            print("Invalid choice. Please choose 1, 2, 3, 4, or 5.")
            continue

        first_number = get_number("Enter first number: ")
        second_number = get_number("Enter second number: ")

        name, function = operation
        try:
            result = function(first_number, second_number)
        except ZeroDivisionError as error:
            print(error)
            continue

        print(f"{name} result: {result}")


if __name__ == "__main__":
    main()
