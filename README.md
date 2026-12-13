# Library Management System

A command-line library management system in Python. It manages books, members, loans, returns and late fines, and keeps all data in a local JSON file.

## Requirements

Python 3, standard library only. There is nothing to install.

## Getting started

```sh
python3 library_management.py
```

Data is saved to `library_data.json` in the current directory, which is created on first run. When the library is empty, a few sample books and members are added so the menus have something to show.

## Features

| # | Menu option | What it does |
|---|---|---|
| 1 | Add book | Add a title to the catalogue |
| 2 | Remove book | Remove a title |
| 3 | View all books | List the catalogue |
| 4 | Search books | Search by title, author, genre or ID |
| 5 | Register member | Add a library member |
| 6 | Remove member | Remove a member |
| 7 | View all members | List members |
| 8 | Issue book | Lend a book to a member |
| 9 | Return book | Return a book and calculate any fine |
| 10 | Member details | A member's loans and fines paid |
| 11 | Overdue books | Loans past their due date |
| 12 | Recent transactions | Issue and return history |
| 13 | Library statistics | Summary figures |

## Loan rules

Set at the top of `library_management.py`:

| Setting | Default | Meaning |
|---|---|---|
| `LOAN_DAYS` | 14 | Days before a loan is due |
| `FINE_PER_DAY` | 2 | Fine for each day a book is returned late |
| `DATA_FILE` | `library_data.json` | Where data is stored |

## Design

The program is organised around three classes, `Book`, `Member` and `Library`, with menu functions that validate input (`read_text`, `read_int`) before calling into `Library`. Every change is written straight back to the JSON file.
