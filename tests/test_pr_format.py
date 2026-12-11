import unicodedata
import unittest

from scripts.check_pr_format import validate_format

BODY = """## 1. Vấn đề
PR chưa có kiểm tra định dạng nên khó review.

## 2. Sửa
Thêm check title và ba mục description.

## 3. Minh chứng
Đã chạy python -m unittest discover -s tests -v, kết quả thành công.
"""


class PullRequestFormatTests(unittest.TestCase):
    def test_valid_titles_with_scope_and_vietnamese(self):
        for title in ["ci: kiểm tra định dạng PR", "fix(knn): xử lý dữ liệu thiếu",
                      "feat!: thay đổi schema", "refactor(data_mining): dùng pipeline chung"]:
            with self.subTest(title=title):
                validate_format(title, BODY)

    def test_invalid_titles(self):
        for title in [None, "", "Update files", "CI: add check", "ci:add check",
                      "fix: ", "ci: TODO", "ci: TODO ", "ci: ...", "ci: title\nnew line",
                      "ci: " + "x" * 97, "fix(Bad Scope): add check"]:
            with self.subTest(title=title), self.assertRaises(ValueError):
                validate_format(title, BODY)

    def test_missing_or_reordered_sections(self):
        for body in [None, "", BODY.replace("## 2. Sửa", "## 2. Changes"),
                     BODY.replace("## 1. Vấn đề", "## 2. Sửa", 1),
                     BODY + "\n## 4. Khác\nMore content", "```markdown\n" + BODY + "```"]:
            with self.subTest(body=body), self.assertRaises(ValueError):
                validate_format("ci: validate PR format", body)

    def test_duplicate_section_rejected(self):
        with self.assertRaises(ValueError):
            validate_format("ci: validate PR format", BODY + "\n## 3. Minh chứng\nMore evidence")

    def test_empty_placeholder_or_comment_only_section_rejected(self):
        for content in ["", "<!-- Điền minh chứng -->", "TODO", "...", "- [ ]", "- [ ] TBD",
                        "```text\n```", "<!-- unclosed comment"]:
            body = BODY[:BODY.index("## 3. Minh chứng")] + "## 3. Minh chứng\n" + content
            with self.subTest(content=content), self.assertRaises(ValueError):
                validate_format("ci: validate PR format", body)

    def test_headings_inside_comments_or_code_are_ignored(self):
        body = BODY + "\n<!--\n## 1. Vấn đề\n-->\n```markdown\n## 2. Sửa\n```\n"
        validate_format("test: ignore quoted Markdown headings", body)

    def test_crlf_and_decomposed_unicode_are_supported(self):
        body = unicodedata.normalize("NFD", BODY).replace("\n", "\r\n")
        validate_format("docs: làm rõ cách viết PR", body)

    def test_screenshot_link_or_test_log_counts_as_evidence(self):
        for evidence in ["![Kết quả](https://example.com/evidence.png)",
                         "```text\nRan 20 tests: OK\n```", "- [x] Đã đọc lại tài liệu và đối chiếu đường dẫn."]:
            body = BODY[:BODY.index("## 3. Minh chứng")] + "## 3. Minh chứng\n" + evidence
            validate_format("ci: validate PR format", body)
