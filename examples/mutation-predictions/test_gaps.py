"""One test for each surviving mutant that a user could notice. Written after the run."""

import unittest

from floor import Floor


class GapTest(unittest.TestCase):
    def setUp(self):
        self.floor = Floor(max_talk=1000, queue_limit=2)

    def test_default_talk_time(self):  # M02
        floor = Floor()
        floor.request("ann", 0)
        self.assertEqual(floor.remaining(0), 30_000)

    def test_default_queue_holds_two(self):  # M03
        floor = Floor()
        for user in ("ann", "bob", "cat"):
            floor.request(user, 0)
        self.assertEqual(floor.request("dan", 0), "denied")

    def test_default_priority_is_the_lowest(self):  # M08
        self.floor.request("ann", 0)
        self.assertEqual(self.floor.request("bob", 10, priority=1), "granted")

    def test_request_after_time_ran_out(self):  # M09
        self.floor.request("ann", 0)
        self.assertEqual(self.floor.request("bob", 1000), "granted")

    def test_interrupting_user_gives_up_the_place_in_line(self):  # M14
        self.floor.request("ann", 0)
        self.floor.request("bob", 10)
        self.floor.request("bob", 20, priority=5)
        self.floor.release("bob", 30)
        self.assertIsNone(self.floor.talker(30))

    def test_release_after_time_ran_out(self):  # M21
        self.floor.request("ann", 0)
        self.assertFalse(self.floor.release("ann", 1000))

    def test_remaining_after_time_ran_out(self):  # M30
        self.floor.request("ann", 0)
        self.assertEqual(self.floor.remaining(1500), 0)

    def test_remaining_counts_from_the_grant(self):  # M34
        self.floor.request("ann", 200)
        self.assertEqual(self.floor.remaining(600), 600)


if __name__ == "__main__":
    unittest.main()
