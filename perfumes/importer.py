"""Create and update perfumes from a CSV file."""

import csv
import io
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.core.files.storage import default_storage
from django.db import transaction

from .models import Brand, Category, Perfume

REQUIRED_COLUMNS = [
    'name', 'brand', 'categories', 'description', 'price', 'size_ml',
]
OPTIONAL_COLUMNS = ['rrp', 'launch_year', 'image']

IMAGE_FOLDER = 'perfume_images/'
PLACEHOLDER_IMAGE = IMAGE_FOLDER + 'placeholder.jpg'


class ImportFailed(Exception):
    """Raised with a list of messages when a file cannot be imported."""

    def __init__(self, errors):
        super().__init__('\n'.join(errors))
        self.errors = errors


def import_perfumes(csv_bytes):
    """
    Import every row, or nothing at all if any row is invalid.

    A row updates the existing perfume with the same brand, name and size,
    so the same file can be imported again without creating duplicates.
    Blank optional columns leave the existing value alone.

    Returns a (created, updated) tuple.
    """
    rows = read_rows(csv_bytes)
    errors = []
    seen = {}
    created = updated = 0

    with transaction.atomic():
        for line, row in rows:
            try:
                key = (
                    row['brand'].lower(), row['name'].lower(), row['size_ml']
                )
                if key in seen:
                    raise ValidationError(
                        f'same brand, name and size as line {seen[key]}'
                    )
                seen[key] = line

                if save_row(row):
                    created += 1
                else:
                    updated += 1
            except ValidationError as error:
                errors.append(f'Line {line}: {describe(error)}')

        if errors:
            raise ImportFailed(errors)

    return created, updated


def read_rows(csv_bytes):
    try:
        # utf-8-sig also accepts the marker Excel adds to CSV files
        text = csv_bytes.decode('utf-8-sig')
    except UnicodeDecodeError:
        raise ImportFailed(['Save the file as CSV UTF-8 and try again.'])

    reader = csv.DictReader(io.StringIO(text, newline=''))

    try:
        headers = [(h or '').strip().lower() for h in reader.fieldnames or []]
        reader.fieldnames = headers

        missing = [c for c in REQUIRED_COLUMNS if c not in headers]
        if missing:
            raise ImportFailed([f'Missing columns: {", ".join(missing)}'])

        rows = []
        for raw in reader:
            if None in raw:
                raise ImportFailed([
                    f'Line {reader.line_num}: too many columns. Put quotes '
                    'around any text that contains a comma.'
                ])
            row = {
                column: (raw.get(column) or '').strip()
                for column in REQUIRED_COLUMNS + OPTIONAL_COLUMNS
            }
            if any(row.values()):
                rows.append((reader.line_num, row))
    except csv.Error as error:
        raise ImportFailed([f'This is not a valid CSV file: {error}'])

    if not rows:
        raise ImportFailed(['The file has no products in it.'])

    return rows


def save_row(row):
    """Save one row and return True if it created a new perfume."""
    blank = [c for c in REQUIRED_COLUMNS if not row[c]]
    if blank:
        raise ValidationError(f'{", ".join(blank)} cannot be blank')

    size_ml = parse_whole_number(row['size_ml'], 'size_ml')
    category_names = [
        name.strip() for name in row['categories'].split('|') if name.strip()
    ]
    if not category_names:
        raise ValidationError('categories cannot be blank')

    brand = get_or_create_by_name(Brand, row['brand'])
    perfume = Perfume.objects.filter(
        brand=brand, name__iexact=row['name'], size_ml=size_ml
    ).first()
    is_new = perfume is None

    if is_new:
        perfume = Perfume(
            brand=brand,
            name=row['name'],
            size_ml=size_ml,
            image=PLACEHOLDER_IMAGE,
        )

    perfume.description = row['description']
    perfume.price = parse_price(row['price'], 'price')

    if row['rrp']:
        perfume.rrp = parse_price(row['rrp'], 'rrp')
    if row['launch_year']:
        perfume.launch_year = parse_whole_number(
            row['launch_year'], 'launch_year'
        )
    if row['image']:
        perfume.image = find_image(row['image'])

    perfume.full_clean()
    perfume.save()
    perfume.category.set(
        [get_or_create_by_name(Category, name) for name in category_names]
    )

    return is_new


def get_or_create_by_name(model, name):
    existing = model.objects.filter(name__iexact=name).first()
    if existing:
        return existing

    instance = model(name=name)
    instance.full_clean()
    instance.save()
    return instance


def parse_price(value, column):
    try:
        price = Decimal(value)
    except InvalidOperation:
        price = None

    if price is None or not price.is_finite() or price <= 0:
        raise ValidationError(f'{column} "{value}" is not a valid price')

    return price


def parse_whole_number(value, column):
    if not (value.isascii() and value.isdigit()) or int(value) == 0:
        raise ValidationError(f'{column} "{value}" is not a whole number')

    return int(value)


def find_image(filename):
    """Return the stored path of an image already in media/perfume_images."""
    if '/' in filename or '\\' in filename:
        raise ValidationError('image must be a file name, not a path')

    path = IMAGE_FOLDER + filename
    if not default_storage.exists(path):
        raise ValidationError(f'image "{filename}" is not in media/{IMAGE_FOLDER}')

    return path


def describe(error):
    if hasattr(error, 'error_dict'):
        return '; '.join(
            f'{field}: {" ".join(messages)}'
            for field, messages in error.message_dict.items()
        )
    return ' '.join(error.messages)
