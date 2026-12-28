import unittest

from floor import Floor


class FloorTest(unittest.TestCase):
    def setUp(self):
        self.floor = Floor(max_talk=1000, queue_limit=2)

    def test_first_request_is_granted(self):
        self.assertEqual(self.floor.request("ann", 0), "granted")
        self.assertEqual(self.floor.talker(0), "ann")

    def test_repeated_request_by_the_talker_is_granted(self):
        self.floor.request("ann", 0)
        self.assertEqual(self.floor.request("ann", 100), "granted")

    def test_second_user_waits(self):
        self.floor.request("ann", 0)
        self.assertEqual(self.floor.request("bob", 10), "queued")
        self.assertEqual(self.floor.talker(10), "ann")

    def test_repeated_request_keeps_one_place_in_the_queue(self):
        self.floor.request("ann", 0)
        self.floor.request("bob", 10)
        self.assertEqual(self.floor.request("bob", 20), "queued")
        self.assertEqual(self.floor.request("cat", 30), "queued")

    def test_full_queue_denies(self):
        self.floor.request("ann", 0)
        self.floor.request("bob", 10)
        self.floor.request("cat", 20)
        self.assertEqual(self.floor.request("dan", 30), "denied")

    def test_release_passes_the_floor_to_the_first_in_line(self):
        self.floor.request("ann", 0)
        self.floor.request("bob", 10)
        self.floor.request("cat", 20)
        self.assertTrue(self.floor.release("ann", 100))
        self.assertEqual(self.floor.talker(100), "bob")

    def test_release_with_an_empty_queue_frees_the_floor(self):
        self.floor.request("ann", 0)
        self.floor.release("ann", 100)
        self.assertIsNone(self.floor.talker(100))
        self.assertEqual(self.floor.remaining(100), 0)

    def test_release_by_a_waiting_user_leaves_the_queue(self):
        self.floor.request("ann", 0)
        self.floor.request("bob", 10)
        self.assertFalse(self.floor.release("bob", 20))
        self.floor.release("ann", 30)
        self.assertIsNone(self.floor.talker(30))

    def test_higher_priority_interrupts(self):
        self.floor.request("ann", 0)
        self.assertEqual(self.floor.request("chief", 50, priority=5), "granted")
        self.assertEqual(self.floor.talker(50), "chief")

    def test_higher_priority_waits_at_the_front(self):
        self.floor.request("chief", 0, priority=5)
        self.floor.request("bob", 10)
        self.floor.request("medic", 20, priority=3)
        self.floor.release("chief", 30)
        self.assertEqual(self.floor.talker(30), "medic")

    def test_talk_time_runs_out(self):
        self.floor.request("ann", 0)
        self.floor.request("bob", 10)
        self.assertEqual(self.floor.talker(999), "ann")
        self.assertEqual(self.floor.talker(1000), "bob")

    def test_remaining_time(self):
        self.floor.request("ann", 0)
        self.assertEqual(self.floor.remaining(400), 600)


if __name__ == "__main__":
    unittest.main()
