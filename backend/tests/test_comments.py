import unittest
from unittest.mock import Mock
from uuid import uuid4

from app.models.post import Post
from app.services.comments import CommentPostNotFoundError, CommentService


class CommentServiceTests(unittest.TestCase):
    def test_list_for_post_returns_comments(self):
        post_id = uuid4()
        comments = [Mock(), Mock()]
        db = Mock()
        db.get.return_value = Mock(spec=Post)
        db.scalars.return_value.all.return_value = comments

        result = CommentService(db, moderation_service=Mock()).list_for_post(post_id)

        self.assertEqual(result, comments)
        db.get.assert_called_once_with(Post, post_id)

    def test_list_for_missing_post_raises_not_found(self):
        post_id = uuid4()
        db = Mock()
        db.get.return_value = None

        with self.assertRaises(CommentPostNotFoundError):
            CommentService(db, moderation_service=Mock()).list_for_post(post_id)

        db.scalars.assert_not_called()


if __name__ == "__main__":
    unittest.main()
