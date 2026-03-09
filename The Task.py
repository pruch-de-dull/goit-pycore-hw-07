from collections import UserDict
from datetime import datetime, timedelta, date
from typing import Optional


class Field:
    """Base class for record fields."""

    def __init__(self, value: str) -> None:
        self.value = value

    def __str__(self) -> str:
        return str(self.value)


class Name(Field):
    """Stores a contact's name."""


class Phone(Field):
    """Stores a phone number; must be exactly 10 digits."""

    def __init__(self, value: str) -> None:
        if not value.isdigit() or len(value) != 10:
            raise ValueError("Phone number must contain exactly 10 digits.")
        super().__init__(value)


class Birthday(Field):
    """Stores a birthday in DD.MM.YYYY format."""

    def __init__(self, value: str) -> None:
        try:
            self.date_obj: date = datetime.strptime(value, "%d.%m.%Y").date()
            super().__init__(value)
        except ValueError:
            raise ValueError("Invalid date format. Use DD.MM.YYYY")


class Record:
    """Represents a single contact with a name, phones, and an optional birthday."""

    def __init__(self, name: str) -> None:
        self.name = Name(name)
        self.phones: list[Phone] = []
        self.birthday: Optional[Birthday] = None

    def add_phone(self, phone: str) -> None:
        """Add a new phone number to the record."""
        self.phones.append(Phone(phone))

    def edit_phone(self, old_phone: str, new_phone: str) -> None:
        """Replace an existing phone number with a new one."""
        for i, p in enumerate(self.phones):
            if p.value == old_phone:
                self.phones[i] = Phone(new_phone)
                return
        raise ValueError("Phone number not found.")

    def find_phone(self, phone: str) -> Optional[Phone]:
        """Return the Phone object matching the given number, or None."""
        for p in self.phones:
            if p.value == phone:
                return p
        return None

    def add_birthday(self, birthday: str) -> None:
        """Set the contact's birthday."""
        self.birthday = Birthday(birthday)

    def __str__(self) -> str:
        bd_str = f", birthday: {self.birthday.value}" if self.birthday else ""
        phones_str = "; ".join(p.value for p in self.phones)
        return f"Contact name: {self.name.value}, phones: {phones_str}{bd_str}"


def _next_birthday(bd: date, today: date) -> date:
    """
    Return the next occurrence of *bd* on or after *today*.

    Handles the Feb-29 edge case: if the birthday falls on Feb 29 and the
    target year is not a leap year, the congratulation is moved to Mar 1.
    """
    try:
        candidate = bd.replace(year=today.year)
    except ValueError:
        # Feb 29 does not exist in today's year → use Mar 1
        candidate = date(today.year, 3, 1)

    if candidate < today:
        try:
            candidate = bd.replace(year=today.year + 1)
        except ValueError:
            # Feb 29 does not exist next year either → use Mar 1
            candidate = date(today.year + 1, 3, 1)

    return candidate


class AddressBook(UserDict):
    """A dictionary-based address book that stores Record objects."""

    def add_record(self, record: Record) -> None:
        """Add or overwrite a record in the book."""
        self.data[record.name.value] = record

    def find(self, name: str) -> Optional[Record]:
        """Return the Record for *name*, or None if not found."""
        return self.data.get(name)

    def delete(self, name: str) -> None:
        """Remove the record for *name* if it exists."""
        if name in self.data:
            del self.data[name]

    def get_upcoming_birthdays(self) -> list[dict[str, str]]:
        """
        Return contacts whose birthday falls within the next 7 days.

        If the birthday lands on a weekend the congratulation date is
        shifted to the following Monday.
        """
        today = datetime.today().date()
        upcoming: list[dict[str, str]] = []

        for record in self.data.values():
            if not record.birthday:
                continue

            congrat_day = _next_birthday(record.birthday.date_obj, today)
            days_until = (congrat_day - today).days

            if 0 <= days_until <= 7:
                # Shift weekend birthdays to Monday
                if congrat_day.weekday() == 5:   # Saturday
                    congrat_day += timedelta(days=2)
                elif congrat_day.weekday() == 6:  # Sunday
                    congrat_day += timedelta(days=1)

                upcoming.append(
                    {
                        "name": record.name.value,
                        "congratulation_date": congrat_day.strftime("%d.%m.%Y"),
                    }
                )

        return upcoming


# ---------------------------------------------------------------------------
# Decorators & helpers
# ---------------------------------------------------------------------------

def input_error(func):
    """Decorator that converts common exceptions into user-friendly strings."""

    def inner(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ValueError as e:
            return str(e) if str(e) else "Give me name and phone/birthday please."
        except KeyError:
            return "Contact not found."
        except IndexError:
            return "Enter user name and the required arguments."

    return inner


def parse_input(user_input: str) -> tuple[str, ...]:
    """Split raw input into a (command, *args) tuple."""
    cmd, *args = user_input.split()
    return cmd.strip().lower(), *args


# ---------------------------------------------------------------------------
# Command handlers
# ---------------------------------------------------------------------------

@input_error
def add_contact(args: list[str], book: AddressBook) -> str:
    """Add a new contact or append a phone to an existing one."""
    name, phone, *_ = args
    record = book.find(name)
    message = "Contact updated."
    if record is None:
        record = Record(name)
        book.add_record(record)
        message = "Contact added."
    if phone:
        record.add_phone(phone)
    return message


@input_error
def change_contact(args: list[str], book: AddressBook) -> str:
    """Replace an existing phone number for a contact."""
    name, old_phone, new_phone, *_ = args
    record = book.find(name)
    if record:
        record.edit_phone(old_phone, new_phone)
        return "Contact updated."
    raise KeyError


@input_error
def show_phone(args: list[str], book: AddressBook) -> str:
    """Display all phone numbers saved for a contact."""
    name, *_ = args
    record = book.find(name)
    if record:
        if record.phones:
            return f"{name}'s phones: {', '.join(p.value for p in record.phones)}"
        return f"{name} has no phones saved."
    raise KeyError


@input_error
def show_all(args: list[str], book: AddressBook) -> str:
    """Display every record in the address book."""
    if not book.data:
        return "Address book is empty."
    return "\n".join(str(record) for record in book.data.values())


@input_error
def add_birthday(args: list[str], book: AddressBook) -> str:
    """Set a birthday for the specified contact."""
    name, birthday, *_ = args
    record = book.find(name)
    if record:
        record.add_birthday(birthday)
        return "Birthday added."
    raise KeyError


@input_error
def show_birthday(args: list[str], book: AddressBook) -> str:
    """Show the birthday of the specified contact."""
    name, *_ = args
    record = book.find(name)
    if record:
        if record.birthday:
            return f"{name}'s birthday is {record.birthday.value}"
        return f"{name} has no birthday set."
    raise KeyError


@input_error
def birthdays(args: list[str], book: AddressBook) -> str:
    """List contacts with birthdays in the next 7 days."""
    upcoming = book.get_upcoming_birthdays()
    if not upcoming:
        return "No upcoming birthdays next week."
    return "\n".join(
        f"{item['name']} - {item['congratulation_date']}" for item in upcoming
    )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

COMMANDS: dict[str, callable] = {
    "add": add_contact,
    "change": change_contact,
    "phone": show_phone,
    "all": show_all,
    "add-birthday": add_birthday,
    "show-birthday": show_birthday,
    "birthdays": birthdays,
}


def main() -> None:
    """Run the interactive assistant bot."""
    book = AddressBook()
    print("Welcome to the assistant bot!")

    while True:
        user_input = input("Enter a command: ").strip()
        if not user_input:
            continue

        command, *args = parse_input(user_input)

        if command in ("close", "exit"):
            print("Good bye!")
            break
        elif command == "hello":
            print("How can I help you?")
        elif command in COMMANDS:
            print(COMMANDS[command](args, book))
        else:
            print("Invalid command.")


if __name__ == "__main__":
    main()
