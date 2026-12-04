import json
import unittest
from datetime import datetime

import result_view


class ResultViewTests(unittest.TestCase):
    def test_login_status_becomes_a_card(self):
        payload = {
            "ok": True,
            "data": {
                "logged_in": True,
                "expires_at": "2026-12-04T16:36:43+08:00",
                "access_token": "secret-value",
                "open_id": "openid-1",
            },
        }
        blocks = result_view.build(json.dumps(payload), "auth-status")
        card = _only(blocks, "card")
        self.assertEqual(card.title, "登录状态")
        values = dict(card.rows)
        self.assertEqual(values["登录状态"], "已登录")
        self.assertEqual(values["OpenID"], "openid-1")
        self.assertNotIn("secret-value", str(card.rows))
        self.assertNotIn("access_token", str(card.rows))

    def test_video_list_becomes_a_table(self):
        payload = {
            "ok": True,
            "data": {
                "aweme_list": [
                    {
                        "aweme_id": "100",
                        "desc": "第一条",
                        "create_time": 1700000000,
                        "author": {"nickname": "作者甲"},
                        "statistics": {"digg_count": 8, "comment_count": 2},
                        "voice_id": "should-hide",
                    }
                ]
            },
        }
        blocks = result_view.build(json.dumps(payload), "video-list")
        table = _only(blocks, "table")
        self.assertTrue(table.title.startswith("作品"))
        self.assertIn("文案", table.columns)
        self.assertIn("昵称", table.columns)
        self.assertIn("点赞", table.columns)
        self.assertIn("第一条", table.rows[0])
        self.assertIn("作者甲", table.rows[0])
        self.assertNotIn("should-hide", str(table.rows))
        shown = datetime.fromtimestamp(1700000000).strftime("%Y-%m-%d %H:%M")
        self.assertIn(shown, table.rows[0])

    def test_gateway_wrapper_and_scene_names(self):
        payload = {
            "ok": True,
            "data": {"err_no": 0, "data": {"BizIdList": ["comment", "format"], "follower_count": 0}},
        }
        blocks = result_view.build(json.dumps(payload), "avatar-biz-list")
        card = _only(blocks, "card")
        values = dict(card.rows)
        self.assertEqual(values["已开通场景"], "评论、AI 聊天")
        self.assertEqual(values["粉丝"], "0")

    def test_search_item_uses_the_inner_video(self):
        payload = {
            "ok": True,
            "data": {"business_data": [{"data": {"aweme_info": {"desc": "搜索到的视频", "aweme_id": "9"}}}]},
        }
        blocks = result_view.build(json.dumps(payload), "search-video")
        table = _only(blocks, "table")
        self.assertIn("搜索到的视频", table.rows[0])

    def test_failure_keeps_the_server_message(self):
        payload = {"ok": False, "error": {"code": "AUTH_REQUIRED", "message": "需要登录"}}
        blocks = result_view.build(json.dumps(payload))
        self.assertEqual(blocks[0].title, "没有成功")
        self.assertEqual(dict(_only(blocks, "card").rows)["说明"], "需要登录")

    def test_plain_text_stays_plain(self):
        self.assertIsNone(result_view.build("请先填写关键词。"))


def _only(blocks, kind):
    matched = [block for block in blocks if block.kind == kind]
    assert len(matched) == 1, blocks
    return matched[0]


if __name__ == "__main__":
    unittest.main()
