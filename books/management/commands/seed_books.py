"""Create demonstration users, books and requests.

Usage:  python manage.py seed_books
Safe to run more than once (existing sample data is reused).
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from books.models import Book, Category
from borrowing.models import BookRequest

User = get_user_model()
DEMO_PASSWORD = "Demo@12345"

USERS = [
    ("asha", "Asha Menon", "MSc Data Science"),
    ("rahul", "Rahul Verma", "MSc Statistics"),
    ("meera", "Meera Nair", "MSc Computer Science"),
    ("kiran", "Kiran Rao", "MSc Mathematics"),
]

# (title, author, edition, copies, status, category, description)
BOOKS = [
    ("Introduction to Algorithms", "Thomas H. Cormen", 4, 2, "available", "Textbooks", "The standard reference on algorithm design and analysis, with clear pseudocode and exercises."),
    ("Python for Data Analysis", "Wes McKinney", 3, 1, "available", "Textbooks", "Practical data wrangling with pandas, NumPy and Jupyter."),
    ("Deep Learning", "Ian Goodfellow", 1, 1, "reserved", "Textbooks", "Foundations of neural networks, optimisation and modern architectures."),
    ("Pattern Recognition and Machine Learning", "Christopher M. Bishop", 1, 1, "available", "Textbooks", "A Bayesian view of machine learning with worked derivations."),
    ("The Elements of Statistical Learning", "Trevor Hastie", 2, 1, "borrowed", "Textbooks", "Statistical learning methods, from linear models to boosting."),
    ("Artificial Intelligence: A Modern Approach", "Stuart Russell", 4, 2, "available", "Textbooks", "A broad introduction to agents, search, logic and learning."),
    ("Database System Concepts", "Abraham Silberschatz", 7, 1, "available", "Textbooks", "Relational design, SQL, transactions and storage."),
    ("Computer Networking: A Top-Down Approach", "James F. Kurose", 8, 1, "available", "Textbooks", "Networking explained from applications down to links."),
    ("Operating System Concepts", "Abraham Silberschatz", 10, 1, "reserved", "Textbooks", "Processes, memory, file systems and security."),
    ("Probability and Statistics for Engineers", "Sheldon M. Ross", 5, 2, "available", "Textbooks", "Clear probability theory with plenty of examples."),
    ("Linear Algebra Done Right", "Sheldon Axler", 4, 1, "available", "Textbooks", "A proof-based path through vector spaces and operators."),
    ("Convex Optimization", "Stephen Boyd", 1, 1, "available", "Textbooks", "Convex sets, functions and algorithms with applications."),
    ("Python Quick Reference Manual", "Alex Martelli", 3, 2, "available", "Reference Manuals", "Compact reference for Python syntax and the standard library."),
    ("SQL Pocket Guide", "Jonathan Gennick", 4, 1, "available", "Reference Manuals", "Pocket-size SQL syntax reference across major databases."),
    ("Git Command Reference", "Scott Chacon", 2, 1, "borrowed", "Reference Manuals", "Everyday and advanced Git commands explained briefly."),
    ("R Cookbook", "J.D. Long", 2, 1, "available", "Reference Manuals", "Recipes for data import, graphics and statistical tests in R."),
    ("Regular Expressions Pocket Reference", "Tony Stubblebine", 3, 1, "available", "Reference Manuals", "Quick lookup of regex syntax and flavours."),
    ("GATE Data Science and AI Practice Guide", "Panel of Educators", 3, 2, "available", "Exam Guides", "Topic-wise questions with solutions for GATE DA preparation."),
    ("Machine Learning Interview Handbook", "Chip Huyen", 1, 1, "available", "Exam Guides", "Common ML interview questions and how to approach them."),
    ("Statistics Exam Prep Workbook", "Neil A. Weiss", 2, 1, "reserved", "Exam Guides", "Solved problems arranged by exam topic."),
    ("Data Structures Quick Revision Guide", "Narasimha Karumanchi", 5, 3, "available", "Exam Guides", "Last-minute revision of trees, graphs, heaps and hashing."),
    ("Discrete Mathematics Exam Companion", "Kenneth H. Rosen", 7, 1, "available", "Exam Guides", "Logic, sets, combinatorics and graph theory problems."),
    ("Handwritten Notes: Machine Learning", "Class Notes", 1, 1, "available", "Study Notes", "Clear lecture notes covering regression to ensembles."),
    ("Handwritten Notes: Big Data Analytics", "Class Notes", 1, 1, "available", "Study Notes", "Hadoop, Spark and streaming concepts summarised."),
    ("Research Methodology: A Step-by-Step Guide", "Ranjit Kumar", 5, 2, "available", "Research Papers", "Planning, writing and publishing academic research."),
    ("Thesis Writing for Postgraduates", "Joan Bolker", 1, 1, "available", "Research Papers", "Practical advice for drafting and finishing a thesis."),
    ("Mathematics for Machine Learning", "Marc Peter Deisenroth", 1, 2, "available", "Other", "The linear algebra, calculus and probability behind ML."),
    ("Storytelling with Data", "Cole Nussbaumer Knaflic", 1, 1, "available", "Other", "Designing charts that communicate clearly."),
]


def make_isbn13(index):
    """Build a valid ISBN-13 (correct check digit) for demonstration data."""
    body = f"97881{index:07d}"[:12]
    total = sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(body))
    return body + str((10 - total % 10) % 10)


class Command(BaseCommand):
    help = "Create sample users, book listings and borrowing requests."

    def handle(self, *args, **options):
        users = []
        for username, full_name, department in USERS:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={"email": f"{username}@example.com",
                          "first_name": full_name.split()[0], "last_name": full_name.split()[1]},
            )
            if created:
                user.set_password(DEMO_PASSWORD)
                user.save()
                user.profile.department = department
                user.profile.bio = "Postgraduate resident happy to share study resources."
                user.profile.save()
            users.append(user)

        categories = {c.name: c for c in Category.objects.all()}
        created_books = 0
        for index, (title, author, edition, copies, status, cat, desc) in enumerate(BOOKS):
            owner = users[index % len(users)]
            _, created = Book.objects.get_or_create(
                owner=owner, isbn=make_isbn13(index + 1),
                defaults={"title": title, "author": author, "edition": edition, "copies": copies,
                          "status": status, "category": categories.get(cat), "description": desc},
            )
            created_books += int(created)

        sample_books = Book.objects.filter(owner=users[0]).first(), Book.objects.filter(owner=users[1]).first()
        if sample_books[0] and BookRequest.objects.count() == 0:
            BookRequest.objects.create(
                requester=users[1], book=sample_books[0], owner=sample_books[0].owner,
                book_title=sample_books[0].title, request_type="borrow",
                message="Hi! Could I borrow this for two weeks before my exams?")
            BookRequest.objects.create(
                requester=users[0], book=sample_books[1], owner=sample_books[1].owner,
                book_title=sample_books[1].title, request_type="inquiry",
                message="Is this the latest edition? Please let me know.", status="approved")

        self.stdout.write(self.style.SUCCESS(
            f"Seed complete: {created_books} new books. Demo users: "
            f"{', '.join(u[0] for u in USERS)} (password: {DEMO_PASSWORD})"))
