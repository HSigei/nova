
import unittest
import time
import socket
import threading
import sys
import os

# Add the parent directory to the Python path to allow importing kvlite modules
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from kvlite.datastore import KVStore
from kvlite.server import KVLiteServer

class TestKVStore(unittest.TestCase):

    def setUp(self):
        self.store = KVStore()

    def test_set_get_delete(self):
        self.store.set("key1", "value1")
        self.assertEqual(self.store.get("key1"), "value1")
        self.assertTrue(self.store.delete("key1"))
        self.assertIsNone(self.store.get("key1"))
        self.assertFalse(self.store.delete("nonexistent_key"))

    def test_exists(self):
        self.store.set("key2", "value2")
        self.assertTrue(self.store.exists("key2"))
        self.assertFalse(self.store.exists("nonexistent_key"))

    def test_ttl(self):
        self.store.set("key3", "value3", ttl=1)
        self.assertEqual(self.store.get("key3"), "value3")
        time.sleep(1.1)
        self.assertIsNone(self.store.get("key3"))
        self.assertFalse(self.store.exists("key3"))

    def test_expire_command(self):
        self.store.set("key_expire", "value_expire")
        self.assertTrue(self.store.expire("key_expire", 1))
        self.assertEqual(self.store.ttl("key_expire"), 0) # Should be 0 or 1 depending on timing
        time.sleep(1.1)
        self.assertEqual(self.store.ttl("key_expire"), -2)
        self.assertIsNone(self.store.get("key_expire"))

    def test_incr_decr(self):
        self.store.set("num_key", "10")
        self.assertEqual(self.store.incr("num_key"), 11)
        self.assertEqual(self.store.get("num_key"), 11)
        self.assertEqual(self.store.decr("num_key"), 10)
        self.assertEqual(self.store.get("num_key"), 10)

        self.store.delete("num_key")
        self.assertEqual(self.store.incr("num_key"), 1)
        self.assertEqual(self.store.decr("new_num_key"), -1)

        with self.assertRaises(ValueError):
            self.store.set("bad_num", "abc")
            self.store.incr("bad_num")

    def test_mget_mset(self):
        self.store.mset(["mk1", "mv1", "mk2", "mv2"])
        self.assertEqual(self.store.get("mk1"), "mv1")
        self.assertEqual(self.store.get("mk2"), "mv2")
        self.assertEqual(self.store.mget(["mk1", "nonexistent", "mk2"]), ["mv1", None, "mv2"])

    def test_keys(self):
        self.store.set("user:1:name", "Alice")
        self.store.set("user:2:email", "alice@example.com")
        self.store.set("product:100", "Laptop")
        self.assertEqual(sorted(self.store.keys("user:*:name")), ["user:1:name"])
        self.assertEqual(sorted(self.store.keys("user:*")), ["user:1:name", "user:2:email"])
        self.assertEqual(sorted(self.store.keys("*")), sorted(["user:1:name", "user:2:email", "product:100"]))

    def test_flushdb(self):
        self.store.set("key1", "value1")
        self.store.set("key2", "value2", ttl=10)
        self.store.flushdb()
        self.assertIsNone(self.store.get("key1"))
        self.assertFalse(self.store.exists("key2"))


class TestKVLiteServer(unittest.TestCase):

    def setUp(self):
        self.port = 6380 # Use a different port for testing
        self.server = KVLiteServer(port=self.port)
        self.server_thread = threading.Thread(target=self.server.start)
        self.server_thread.daemon = True
        self.server_thread.start()
        time.sleep(0.1) # Give server a moment to start

    def tearDown(self):
        self.server.stop()
        self.server_thread.join(timeout=1) # Wait for the server thread to finish
        if self.server_thread.is_alive():
            print("Warning: Server thread did not terminate.")

    def _send_command(self, *args):
        try:
            client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            client_socket.connect(('127.0.0.1', self.port))
            command = f"*{len(args)}\r\n"
            for arg in args:
                command += f"${len(str(arg))}\r\n{arg}\r\n"
            client_socket.sendall(command.encode('utf-8'))
            response = self._read_response(client_socket)
            client_socket.close()
            return response
        except ConnectionRefusedError:
            self.fail("Connection refused. Is the server running?")
        except Exception as e:
            self.fail(f"Error sending command: {e}")

    def _read_response(self, client_socket):
        # Basic RESP response parsing. Needs to be more robust for production.
        buffer = b""
        while True:
            chunk = client_socket.recv(4096)
            if not chunk:
                break
            buffer += chunk
            if b'\r\n' in buffer:
                break # For simple responses, one line is enough
        return buffer.decode('utf-8').strip()

    def test_ping(self):
        response = self._send_command("PING")
        self.assertEqual(response, "+PONG")

    def test_set_get(self):
        response = self._send_command("SET", "testkey", "testvalue")
        self.assertEqual(response, "+OK")
        response = self._send_command("GET", "testkey")
        self.assertEqual(response, "$9\r\ntestvalue")

    def test_get_nonexistent(self):
        response = self._send_command("GET", "nonexistentkey")
        self.assertEqual(response, "$-1")

    def test_del(self):
        self._send_command("SET", "delkey", "delvalue")
        response = self._send_command("DEL", "delkey")
        self.assertEqual(response, ":1")
        response = self._send_command("GET", "delkey")
        self.assertEqual(response, "$-1")

    def test_set_with_ex(self):
        response = self._send_command("SET", "exkey", "exvalue", "EX", "1")
        self.assertEqual(response, "+OK")
        response = self._send_command("GET", "exkey")
        self.assertEqual(response, "$7\r\nexvalue")
        time.sleep(1.1)
        response = self._send_command("GET", "exkey")
        self.assertEqual(response, "$-1")

    def test_incr_decr_commands(self):
        self._send_command("SET", "numkey", "10")
        response = self._send_command("INCR", "numkey")
        self.assertEqual(response, ":11")
        response = self._send_command("DECR", "numkey")
        self.assertEqual(response, ":10")
        response = self._send_command("GET", "numkey")
        self.assertEqual(response, "$2\r\n10")

    def test_flushdb_command(self):
        self._send_command("SET", "fkey1", "fval1")
        self._send_command("SET", "fkey2", "fval2")
        response = self._send_command("FLUSHDB")
        self.assertEqual(response, "+OK")
        response = self._send_command("GET", "fkey1")
        self.assertEqual(response, "$-1")
        response = self._send_command("GET", "fkey2")
        self.assertEqual(response, "$-1")

    def test_mset_mget_commands(self):
        response = self._send_command("MSET", "mk1", "mv1", "mk2", "mv2")
        self.assertEqual(response, "+OK")
        response = self._send_command("MGET", "mk1", "mk2", "nonexistent")
        # Expected: *3\r\n$3\r\nmv1\r\n$3\r\nmv2\r\n$-1\r\n
        # Due to basic _read_response, we might only get the first line or partial. 
        # For now, we'll check for parts of the expected response.
        self.assertIn("*3", response)
        self.assertIn("$3\r\nmv1", response)
        self.assertIn("$3\r\nmv2", response)
        self.assertIn("$-1", response)

    def test_keys_command(self):
        self._send_command("SET", "user:1:name", "Alice")
        self._send_command("SET", "user:2:email", "alice@example.com")
        response = self._send_command("KEYS", "user:*:name")
        self.assertIn("*1", response)
        self.assertIn("$11\r\nuser:1:name", response)

    def test_info_command(self):
        response = self._send_command("INFO")
        self.assertIn("# Server", response)
        self.assertIn("kvlite_version:0.1.0", response)
        self.assertIn("tcp_port", response)

    def test_invalid_command(self):
        response = self._send_command("FOOBAR")
        self.assertTrue(response.startswith("-ERR unknown command 'FOOBAR'"))

    def test_invalid_set_arguments(self):
        response = self._send_command("SET", "key_only")
        self.assertTrue(response.startswith("-ERR SET requires at least 2 arguments"))


if __name__ == '__main__':
    unittest.main()
