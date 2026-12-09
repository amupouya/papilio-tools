import pytest

from papilio_tools import mapper

try:
    import msgspec
    from pydantic import BaseModel, Field, RootModel, ValidationError
except ModuleNotFoundError as error:
    if error.name not in {"msgspec", "pydantic"}:
        raise
    pytest.skip(
        "Native mapper test dependencies are not installed", allow_module_level=True
    )


def test_pydantic_uses_native_field_validation_and_defaults() -> None:
    class User(BaseModel):
        id: int = Field(alias="userId", gt=0)
        active: bool = True

    convert = mapper.to(User)
    assert convert({"id": 7}).model_dump(by_alias=True) == {"userId": 7, "active": True}
    with pytest.raises(ValidationError, match="greater than 0"):
        convert({"id": 0})

    convert_root = mapper.to(RootModel[list[int]])
    assert convert_root({"root": [7]}).root == [7]


def test_msgspec_uses_native_decode_names_and_validates_values() -> None:
    class User(msgspec.Struct, rename="camel"):
        user_id: int
        active: bool = True

    convert = mapper.to(User)
    assert convert({"user_id": 7}) == User(7)
    with pytest.raises(msgspec.ValidationError, match="Expected `int`"):
        convert({"user_id": "7"})
