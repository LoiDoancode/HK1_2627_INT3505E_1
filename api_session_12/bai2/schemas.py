from marshmallow import Schema, fields, validate


class LoginSchema(Schema):
    username = fields.Str(required=True, validate=validate.Length(min=3, max=64))
    password = fields.Str(required=True, validate=validate.Length(min=6, max=128))


class BookCreateSchema(Schema):
    title = fields.Str(required=True, validate=validate.Length(min=1, max=120))
    isbn = fields.Str(
        required=True,
        validate=validate.Regexp(r"^\d{10}(\d{3})?$", error="ISBN must be 10 or 13 digits"),
    )
    price_vnd = fields.Float(required=True, validate=validate.Range(min=1, max=100_000_000))
    stock = fields.Int(load_default=0, validate=validate.Range(min=0, max=1_000_000))
    category_id = fields.Int(allow_none=True, load_default=None, validate=validate.Range(min=1))


class BookUpdateSchema(Schema):
    title = fields.Str(validate=validate.Length(min=1, max=120))
    isbn = fields.Str(
        validate=validate.Regexp(r"^\d{10}(\d{3})?$", error="ISBN must be 10 or 13 digits"),
    )
    price_vnd = fields.Float(validate=validate.Range(min=1, max=100_000_000))
    stock = fields.Int(validate=validate.Range(min=0, max=1_000_000))
    category_id = fields.Int(allow_none=True, validate=validate.Range(min=1))
