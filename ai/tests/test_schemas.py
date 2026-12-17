import pytest
from pydantic import ValidationError

from til_ai.schemas import BIGINT_MAX, CamelModel, EntityId


class Post(CamelModel):
    post_id: EntityId
    study_title: str


def test_camel_model_reads_camel_case_and_snake_case():
    assert Post.model_validate({"postId": 1, "studyTitle": "N+1"}) == Post(
        post_id=1, study_title="N+1"
    )


def test_camel_model_writes_camel_case():
    assert Post(post_id=1, study_title="N+1").model_dump() == {"postId": 1, "studyTitle": "N+1"}


@pytest.mark.parametrize("value", [1, BIGINT_MAX], ids=["one", "bigint-max"])
def test_entity_id_accepts_positive_bigint(value):
    assert Post(post_id=value, study_title="N+1").post_id == value


@pytest.mark.parametrize(
    "value",
    [0, -1, BIGINT_MAX + 1, "1", True, 1.0],
    ids=["zero", "negative", "over-bigint", "string", "bool", "float"],
)
def test_entity_id_rejects_non_positive_or_non_integer(value):
    with pytest.raises(ValidationError):
        Post(post_id=value, study_title="N+1")
