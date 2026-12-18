"""Retain the original command-line birthday check without prompting on import."""

from datetime import date

from celebration.model import birthday_stats


def main():
    try:
        birthday = date.fromisoformat(input("Enter your birthdate (YYYY-MM-DD): ").strip())
        if birthday > date.today():
            raise ValueError
    except ValueError:
        print("Please enter a valid date of birth up to today.")
        return 1
    if birthday_stats(birthday).today:
        print("Happy birthday! Have a great day!")
    else:
        print("Be patient. Have a great day!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
