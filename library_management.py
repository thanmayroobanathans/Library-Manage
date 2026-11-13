import json
import os
from datetime import datetime, timedelta

DATA_FILE = "library_data.json"
DATE_FORMAT = "%Y-%m-%d"
LOAN_DAYS = 14
FINE_PER_DAY = 2
MAX_BOOKS = 3


class Book:
    def __init__(self, book_id, title, author, genre, copies, available=None):
        self.book_id = book_id
        self.title = title
        self.author = author
        self.genre = genre
        self.copies = copies
        self.available = copies if available is None else available

    def to_dict(self):
        return dict(self.__dict__)

    def __str__(self):
        return f"{self.book_id:<8}{self.title:<30}{self.author:<22}{self.genre:<14}{self.available}/{self.copies}"


class Member:
    def __init__(self, member_id, name, phone, email, borrowed=None, fines_paid=0):
        self.member_id = member_id
        self.name = name
        self.phone = phone
        self.email = email
        self.borrowed = borrowed if borrowed is not None else []
        self.fines_paid = fines_paid

    def to_dict(self):
        return dict(self.__dict__)

    def __str__(self):
        return f"{self.member_id:<8}{self.name:<22}{self.phone:<14}{self.email:<28}{len(self.borrowed)}"


class Library:
    def __init__(self):
        self.books = {}
        self.members = {}
        self.history = []
        self.load()

    def load(self):
        if not os.path.exists(DATA_FILE):
            return
        with open(DATA_FILE, "r") as f:
            data = json.load(f)
        self.books = {b["book_id"]: Book(**b) for b in data.get("books", [])}
        self.members = {m["member_id"]: Member(**m) for m in data.get("members", [])}
        self.history = data.get("history", [])

    def save(self):
        data = {
            "books": [b.to_dict() for b in self.books.values()],
            "members": [m.to_dict() for m in self.members.values()],
            "history": self.history,
        }
        with open(DATA_FILE, "w") as f:
            json.dump(data, f, indent=4)

    def add_book(self, title, author, genre, copies):
        number = 101
        while f"B{number}" in self.books:
            number += 1
        book_id = f"B{number}"
        self.books[book_id] = Book(book_id, title, author, genre, copies)
        self.save()
        return book_id

    def remove_book(self, book_id):
        book = self.books.get(book_id)
        if book is None:
            return "Book not found"
        if book.available != book.copies:
            return "Copies of this book are currently issued"
        del self.books[book_id]
        self.save()
        return "Book removed"

    def search_books(self, keyword):
        keyword = keyword.lower()
        return [
            b for b in self.books.values()
            if keyword in b.title.lower()
            or keyword in b.author.lower()
            or keyword in b.genre.lower()
            or keyword == b.book_id.lower()
        ]

    def add_member(self, name, phone, email):
        number = 1001
        while f"M{number}" in self.members:
            number += 1
        member_id = f"M{number}"
        self.members[member_id] = Member(member_id, name, phone, email)
        self.save()
        return member_id

    def remove_member(self, member_id):
        member = self.members.get(member_id)
        if member is None:
            return "Member not found"
        if member.borrowed:
            return "Member still has books to return"
        del self.members[member_id]
        self.save()
        return "Member removed"

    def issue_book(self, member_id, book_id):
        member = self.members.get(member_id)
        book = self.books.get(book_id)
        if member is None:
            return False, "Member not found"
        if book is None:
            return False, "Book not found"
        if book.available <= 0:
            return False, "No copies available right now"
        if len(member.borrowed) >= MAX_BOOKS:
            return False, f"Limit of {MAX_BOOKS} books reached"
        if any(item["book_id"] == book_id for item in member.borrowed):
            return False, "Member already has this book"
        today = datetime.now()
        due = today + timedelta(days=LOAN_DAYS)
        member.borrowed.append({
            "book_id": book_id,
            "issue_date": today.strftime(DATE_FORMAT),
            "due_date": due.strftime(DATE_FORMAT),
        })
        book.available -= 1
        self.log("ISSUE", member_id, book_id, 0)
        self.save()
        return True, f"Issued. Due date is {due.strftime(DATE_FORMAT)}"

    def return_book(self, member_id, book_id):
        member = self.members.get(member_id)
        book = self.books.get(book_id)
        if member is None:
            return False, "Member not found", 0
        if book is None:
            return False, "Book not found", 0
        record = next((i for i in member.borrowed if i["book_id"] == book_id), None)
        if record is None:
            return False, "This book was not issued to the member", 0
        due = datetime.strptime(record["due_date"], DATE_FORMAT)
        late_days = max(0, (datetime.now() - due).days)
        fine = late_days * FINE_PER_DAY
        member.borrowed.remove(record)
        member.fines_paid += fine
        book.available += 1
        self.log("RETURN", member_id, book_id, fine)
        self.save()
        return True, "Book returned", fine

    def log(self, action, member_id, book_id, fine):
        self.history.append({
            "action": action,
            "member_id": member_id,
            "book_id": book_id,
            "date": datetime.now().strftime(DATE_FORMAT),
            "fine": fine,
        })

    def overdue_list(self):
        today = datetime.now()
        result = []
        for member in self.members.values():
            for item in member.borrowed:
                due = datetime.strptime(item["due_date"], DATE_FORMAT)
                if today > due:
                    days = (today - due).days
                    result.append((member, item, days, days * FINE_PER_DAY))
        return result

    def statistics(self):
        copies = sum(b.copies for b in self.books.values())
        available = sum(b.available for b in self.books.values())
        return {
            "titles": len(self.books),
            "copies": copies,
            "available": available,
            "issued": copies - available,
            "members": len(self.members),
            "fines": sum(m.fines_paid for m in self.members.values()),
        }


def read_text(prompt):
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("Input cannot be empty")


def read_int(prompt, minimum=1):
    while True:
        value = input(prompt).strip()
        if value.isdigit() and int(value) >= minimum:
            return int(value)
        print(f"Enter a whole number of at least {minimum}")


def print_books(books):
    if not books:
        print("No books found")
        return
    print(f"{'ID':<8}{'Title':<30}{'Author':<22}{'Genre':<14}Avail")
    print("-" * 80)
    for book in books:
        print(book)


def print_members(members):
    if not members:
        print("No members found")
        return
    print(f"{'ID':<8}{'Name':<22}{'Phone':<14}{'Email':<28}Books")
    print("-" * 80)
    for member in members:
        print(member)


def add_book_menu(library):
    title = read_text("Title: ")
    author = read_text("Author: ")
    genre = read_text("Genre: ")
    copies = read_int("Number of copies: ")
    print(f"Book added with ID {library.add_book(title, author, genre, copies)}")


def remove_book_menu(library):
    print(library.remove_book(read_text("Book ID to remove: ").upper()))


def search_menu(library):
    print_books(library.search_books(read_text("Search by title, author, genre or ID: ")))


def add_member_menu(library):
    name = read_text("Name: ")
    phone = read_text("Phone: ")
    email = read_text("Email: ")
    print(f"Member registered with ID {library.add_member(name, phone, email)}")


def remove_member_menu(library):
    print(library.remove_member(read_text("Member ID to remove: ").upper()))


def issue_menu(library):
    member_id = read_text("Member ID: ").upper()
    book_id = read_text("Book ID: ").upper()
    print(library.issue_book(member_id, book_id)[1])


def return_menu(library):
    member_id = read_text("Member ID: ").upper()
    book_id = read_text("Book ID: ").upper()
    ok, message, fine = library.return_book(member_id, book_id)
    print(message)
    if ok and fine > 0:
        print(f"Late fine to collect: Rs. {fine}")


def member_details_menu(library):
    member = library.members.get(read_text("Member ID: ").upper())
    if member is None:
        print("Member not found")
        return
    print(f"Name  : {member.name}")
    print(f"Phone : {member.phone}")
    print(f"Email : {member.email}")
    print(f"Fines paid so far: Rs. {member.fines_paid}")
    if not member.borrowed:
        print("No books currently borrowed")
        return
    print("Currently borrowed:")
    for item in member.borrowed:
        book = library.books.get(item["book_id"])
        title = book.title if book else "Unknown"
        print(f"  {item['book_id']} - {title} (due {item['due_date']})")


def overdue_menu(library):
    rows = library.overdue_list()
    if not rows:
        print("No overdue books")
        return
    print(f"{'Member':<22}{'Book':<10}{'Due':<14}{'Days':<8}Fine")
    print("-" * 64)
    for member, item, days, fine in rows:
        print(f"{member.name:<22}{item['book_id']:<10}{item['due_date']:<14}{days:<8}Rs. {fine}")


def history_menu(library):
    if not library.history:
        print("No transactions yet")
        return
    print(f"{'Date':<14}{'Action':<10}{'Member':<10}{'Book':<10}Fine")
    print("-" * 52)
    for e in library.history[-15:]:
        print(f"{e['date']:<14}{e['action']:<10}{e['member_id']:<10}{e['book_id']:<10}{e['fine']}")


def statistics_menu(library):
    s = library.statistics()
    print(f"Book titles      : {s['titles']}")
    print(f"Total copies     : {s['copies']}")
    print(f"Available copies : {s['available']}")
    print(f"Issued copies    : {s['issued']}")
    print(f"Members          : {s['members']}")
    print(f"Fines collected  : Rs. {s['fines']}")


def seed_sample_data(library):
    if library.books or library.members:
        return
    library.add_book("Python Crash Course", "Eric Matthes", "Programming", 3)
    library.add_book("Engineering Mechanics", "S. Timoshenko", "Engineering", 2)
    library.add_book("Chemical Process Principles", "Hougen Watson", "Chemical", 2)
    library.add_book("Calculus", "James Stewart", "Maths", 4)
    library.add_member("Aaroh Tadas", "9000000001", "aaroh@example.com")
    library.add_member("Arnav Jain", "9000000002", "arnav@example.com")


def main():
    library = Library()
    seed_sample_data(library)
    actions = {
        "1": ("Add book", add_book_menu),
        "2": ("Remove book", remove_book_menu),
        "3": ("View all books", lambda lib: print_books(list(lib.books.values()))),
        "4": ("Search books", search_menu),
        "5": ("Register member", add_member_menu),
        "6": ("Remove member", remove_member_menu),
        "7": ("View all members", lambda lib: print_members(list(lib.members.values()))),
        "8": ("Issue book", issue_menu),
        "9": ("Return book", return_menu),
        "10": ("Member details", member_details_menu),
        "11": ("Overdue books", overdue_menu),
        "12": ("Recent transactions", history_menu),
        "13": ("Library statistics", statistics_menu),
    }
    while True:
        print("\n===== LIBRARY MANAGEMENT SYSTEM =====")
        for key, (label, _) in actions.items():
            print(f"{key:>2}. {label}")
        print(" 0. Exit")
        choice = input("Enter choice: ").strip()
        if choice == "0":
            print("Goodbye")
            break
        action = actions.get(choice)
        if action is None:
            print("Invalid choice")
            continue
        print()
        action[1](library)


if __name__ == "__main__":
    main()
