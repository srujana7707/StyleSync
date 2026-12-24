"""SQL operations on an existing wardrobe transaction."""

from decimal import Decimal

from ..schemas import Garment


class NotFound(Exception):
    pass


def _values(garment: Garment):
    values = garment.model_dump(include=set(Garment.model_fields))
    price = values.pop("price")
    values["price_paise"] = int(price * 100) if price is not None else None
    return values


def _record(row):
    record = dict(row)
    paise = record.pop("price_paise")
    record["price"] = Decimal(paise) / 100 if paise is not None else None
    return record


def get(db, garment_id):
    row = db.execute("SELECT * FROM garments WHERE id = ?", (garment_id,)).fetchone()
    if row is None:
        raise NotFound
    return _record(row)


def list_all(db):
    return [_record(row) for row in db.execute("SELECT * FROM garments ORDER BY id DESC")]


def insert(db, garment, image_name):
    values = _values(garment)
    values["image_path"] = image_name
    # Only schema-defined column names enter the SQL. Bind every user value.
    columns = ", ".join(values)
    placeholders = ", ".join("?" for _ in values)
    cursor = db.execute(f"INSERT INTO garments ({columns}) VALUES ({placeholders})",
                        tuple(values.values()))
    return get(db, cursor.lastrowid)


def update(db, garment_id, changes):
    original = get(db, garment_id)
    fields = {key: original[key] for key in Garment.model_fields}
    if original["category"] == "Other" and changes.get("category", "Other") != "Other":
        fields["custom_category"] = None
    # Validate the merged record so partial edits preserve the category rules.
    values = _values(Garment.model_validate(fields | changes))
    assignments = ", ".join(f"{key} = ?" for key in values)
    db.execute(f"UPDATE garments SET {assignments}, "
               "updated_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id = ?",
               (*values.values(), garment_id))
    return get(db, garment_id)


def delete(db, garment_id):
    db.execute("DELETE FROM garments WHERE id = ?", (garment_id,))
