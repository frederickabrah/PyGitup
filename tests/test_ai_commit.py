import unittest
from unittest.mock import patch, Mock
from pygitup.utils.ai import ai_commit_workflow, generate_ai_commit_message

class TestAICommit(unittest.TestCase):
    @patch('pygitup.utils.ai.get_git_diff')
    @patch('pygitup.utils.ai.call_ai_api')
    @patch('subprocess.run')
    @patch('builtins.input', return_value='y')
    def test_ai_commit_workflow_success(self, mock_input, mock_subprocess, mock_call_ai, mock_get_diff):
        mock_get_diff.return_value = "diff --git a/file.py b/file.py\n+print('hello')"
        mock_call_ai.return_value = "feat: add hello print"

        config = {"github": {"ai_api_key": "test_key", "ai_provider": "gemini"}}
        result = ai_commit_workflow("testuser", "test_token", config)

        self.assertTrue(result)
        mock_subprocess.assert_called_once_with(["git", "commit", "-m", "feat: add hello print"])

    @patch('pygitup.utils.ai.get_git_diff')
    def test_ai_commit_workflow_no_diff(self, mock_get_diff):
        mock_get_diff.return_value = None
        config = {"github": {"ai_api_key": "test_key", "ai_provider": "gemini"}}
        result = ai_commit_workflow("testuser", "test_token", config)
        self.assertFalse(result)

if __name__ == '__main__':
    unittest.main()
