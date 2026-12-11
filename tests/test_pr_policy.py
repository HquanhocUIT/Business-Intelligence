import copy
import unittest

from scripts.check_pr_policy import REPOSITORY, validate_pr


def pull_request(base="dev", head="nguyen/knn", author="nguyen"):
    return {"base": {"ref": base, "repo": {"full_name": REPOSITORY}},
            "head": {"ref": head, "repo": {"full_name": REPOSITORY}},
            "user": {"login": author}}


class PullRequestPolicyTests(unittest.TestCase):
    def test_feature_to_dev_allowed(self):
        validate_pr(pull_request())

    def test_feature_to_main_rejected_even_for_owner(self):
        for author in ["nguyen", "HquanhocUIT"]:
            with self.subTest(author=author), self.assertRaises(ValueError):
                validate_pr(pull_request(base="main", author=author))

    def test_owner_can_promote_dev_to_main(self):
        validate_pr(pull_request(base="main", head="dev", author="HquanhocUIT"))

    def test_other_author_cannot_promote_dev_to_main(self):
        with self.assertRaises(ValueError):
            validate_pr(pull_request(base="main", head="dev"))

    def test_fork_named_dev_cannot_promote_to_main(self):
        pr = pull_request(base="main", head="dev", author="HquanhocUIT")
        pr["head"]["repo"]["full_name"] = "someone/Business-Intelligence"
        with self.assertRaises(ValueError):
            validate_pr(pr)

    def test_deleted_head_repo_rejected(self):
        pr = pull_request(base="main", head="dev", author="HquanhocUIT")
        pr["head"]["repo"] = None
        with self.assertRaises(ValueError):
            validate_pr(pr)

    def test_main_to_dev_rejected(self):
        with self.assertRaises(ValueError):
            validate_pr(pull_request(head="main"))

    def test_unexpected_base_repo_or_branch_rejected(self):
        pr = pull_request()
        bad_repo = copy.deepcopy(pr)
        bad_repo["base"]["repo"]["full_name"] = "someone/another-repo"
        bad_branch = copy.deepcopy(pr)
        bad_branch["base"]["ref"] = "release"
        for invalid in [bad_repo, bad_branch]:
            with self.assertRaises(ValueError):
                validate_pr(invalid)
