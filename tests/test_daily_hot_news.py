import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import daily_hot_news as m

TODAY = "2026-12-21"
OFFICIAL = {"date": TODAY, "data": [{"rank": 1, "title": "官方测试", "url": "https://36kr.com/p/1", "author": "作者"}]}
NEWSNOW = {"status": "success", "items": [{"title": "热榜测试", "url": "https://example.org/article"}]}
OLD_BAIDU = {"data": [{"index": 1, "title": "百度旧接口", "url": "https://example.org/baidu"}]}


class DailyHotNewsTests(unittest.TestCase):
    def test_all_primary_sources(self):
        with patch.object(m, "fetch_json", side_effect=[OFFICIAL, NEWSNOW, NEWSNOW]):
            data = m.fetch_and_normalize(TODAY)
        self.assertEqual({key: len(items) for key, items in data.items()},
                         {"36氪": 1, "百度": 1, "抖音": 1})
        self.assertNotIn("本次暂未获取", m.generate_html(data, TODAY))

    def test_bad_primary_falls_back_and_partial_report(self):
        with patch.object(m, "fetch_json", side_effect=[
            OFFICIAL, ValueError("invalid response"), OLD_BAIDU,
            TimeoutError(), TimeoutError()
        ]):
            data = m.fetch_and_normalize(TODAY)
        self.assertEqual(data["百度"][0]["title"], "百度旧接口")
        self.assertEqual(data["抖音"], [])
        self.assertIn("本次暂未获取：抖音", m.generate_html(data, TODAY))

    def test_no_valid_sources_fails(self):
        with patch.object(m, "fetch_json", side_effect=TimeoutError()):
            with self.assertRaisesRegex(RuntimeError, "所有热榜数据源均不可用"):
                m.fetch_and_normalize(TODAY)

    def test_date_mismatch_not_accepted(self):
        with self.assertRaises(ValueError):
            m.normalize_official_36kr({"date": "2026-12-20", "data": OFFICIAL["data"]}, TODAY)

    def test_unconfigured_push_skipped(self):
        with patch.object(m, "SERVERCHAN_SENDKEY", ""), patch.object(m, "WECHAT_WEBHOOK_KEY", ""), patch.object(m.urllib.request, "urlopen") as network:
            self.assertFalse(m.push_serverchan("test", {}))
            self.assertFalse(m.push_wechat("test", {}))
            network.assert_not_called()

    def test_missing_and_unsafe_urls(self):
        data = m.check_items([{"title": "valid", "url": "javascript:alert(1)"}, {"title": None}], "百度")
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["url"], "")


if __name__ == "__main__":
    unittest.main()
