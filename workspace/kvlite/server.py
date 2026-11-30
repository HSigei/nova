
import socket
import threading
import time
from .datastore import KVStore

class KVLiteServer:
    def __init__(self, host='127.0.0.1', port=6379, password=None):
        self.host = host
        self.port = port
        self.password = password
        self.kv_store = KVStore()
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.running = False
        self.clients = []
        self.pubsub_channels = {}
        self.pubsub_lock = threading.Lock()

    def start(self):
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(5)
        self.running = True
        print(f"KVLite server listening on {self.host}:{self.port}")

        while self.running:
            try:
                client_socket, addr = self.server_socket.accept()
                print(f"Accepted connection from {addr}")
                client_handler = threading.Thread(target=self.handle_client, args=(client_socket,))
                client_handler.daemon = True
                client_handler.start()
                self.clients.append(client_handler)
            except socket.timeout:
                continue
            except Exception as e:
                if self.running:
                    print(f"Server error: {e}")
                break

    def stop(self):
        print("Shutting down KVLite server...")
        self.running = False
        for client_handler in self.clients:
            if client_handler.is_alive():
                # In a real scenario, you'd want to gracefully shut down client connections
                pass
        self.server_socket.close()
        print("KVLite server stopped.")

    def handle_client(self, client_socket):
        authenticated = False if self.password else True
        current_transaction = []
        in_transaction = False

        while self.running:
            try:
                data = client_socket.recv(1024)
                if not data:
                    break

                command_parts = self._parse_command(data.decode('utf-8').strip())
                if not command_parts:
                    self._send_error(client_socket, "ERR unknown command or invalid format")
                    continue

                command_name = command_parts[0].upper()
                args = command_parts[1:]

                if not authenticated and command_name != 'AUTH':
                    self._send_error(client_socket, "NOAUTH Authentication required.")
                    continue

                if in_transaction and command_name not in ['EXEC', 'DISCARD', 'MULTI', 'PING', 'QUIT']:
                    current_transaction.append((command_name, args))
                    self._send_simple_string(client_socket, "QUEUED")
                    continue

                response = self._execute_command(command_name, args, client_socket, current_transaction, in_transaction)
                if response is not None:
                    client_socket.sendall(response.encode('utf-8'))

            except ConnectionResetError:
                print("Client disconnected unexpectedly.")
                break
            except Exception as e:
                print(f"Error handling client: {e}")
                self._send_error(client_socket, f"ERR {e}")

        client_socket.close()
        print("Client connection closed.")

    def _parse_command(self, raw_data):
        # Basic RESP-like parsing for now. This needs to be more robust.
        parts = raw_data.split('\r\n')
        if not parts or not parts[0].startswith('*'):
            return None

        num_args = int(parts[0][1:])
        command_parts = []
        current_part_index = 1
        for _ in range(num_args):
            if current_part_index >= len(parts) or not parts[current_part_index].startswith('$'):
                return None
            length = int(parts[current_part_index][1:])
            current_part_index += 1
            if current_part_index >= len(parts) or len(parts[current_part_index]) != length:
                return None
            command_parts.append(parts[current_part_index])
            current_part_index += 1
        return command_parts

    def _execute_command(self, command_name, args, client_socket, current_transaction, in_transaction):
        response = None
        try:
            if command_name == 'PING':
                response = self._format_simple_string("PONG")
            elif command_name == 'SET':
                if len(args) < 2:
                    raise ValueError("SET requires at least 2 arguments (key, value)")
                key, value = args[0], args[1]
                ttl = None
                if len(args) > 2:
                    if args[2].upper() == 'EX' and len(args) == 4:
                        ttl = int(args[3])
                    else:
                        raise ValueError("Invalid SET options")
                self.kv_store.set(key, value, ttl)
                response = self._format_simple_string("OK")
            elif command_name == 'GET':
                if len(args) != 1:
                    raise ValueError("GET requires 1 argument (key)")
                value = self.kv_store.get(args[0])
                response = self._format_bulk_string(value) if value is not None else self._format_null_bulk_string()
            elif command_name == 'DEL':
                if len(args) == 0:
                    raise ValueError("DEL requires at least 1 argument (key)")
                count = 0
                for key in args:
                    if self.kv_store.delete(key):
                        count += 1
                response = self._format_integer(count)
            elif command_name == 'EXISTS':
                if len(args) == 0:
                    raise ValueError("EXISTS requires at least 1 argument (key)")
                count = 0
                for key in args:
                    if self.kv_store.exists(key):
                        count += 1
                response = self._format_integer(count)
            elif command_name == 'EXPIRE':
                if len(args) != 2:
                    raise ValueError("EXPIRE requires 2 arguments (key, seconds)")
                key, seconds = args[0], int(args[1])
                result = self.kv_store.expire(key, seconds)
                response = self._format_integer(1 if result else 0)
            elif command_name == 'TTL':
                if len(args) != 1:
                    raise ValueError("TTL requires 1 argument (key)")
                ttl_value = self.kv_store.ttl(args[0])
                response = self._format_integer(ttl_value)
            elif command_name == 'INCR':
                if len(args) != 1:
                    raise ValueError("INCR requires 1 argument (key)")
                new_value = self.kv_store.incr(args[0])
                response = self._format_integer(new_value)
            elif command_name == 'DECR':
                if len(args) != 1:
                    raise ValueError("DECR requires 1 argument (key)")
                new_value = self.kv_store.decr(args[0])
                response = self._format_integer(new_value)
            elif command_name == 'MGET':
                if len(args) == 0:
                    raise ValueError("MGET requires at least 1 argument (key)")
                values = self.kv_store.mget(args)
                formatted_values = []
                for value in values:
                    formatted_values.append(self._format_bulk_string(value) if value is not None else self._format_null_bulk_string())
                response = self._format_array(formatted_values)
            elif command_name == 'MSET':
                if len(args) == 0 or len(args) % 2 != 0:
                    raise ValueError("MSET requires an even number of arguments (key1 value1 key2 value2...)")
                self.kv_store.mset(args)
                response = self._format_simple_string("OK")
            elif command_name == 'KEYS':
                if len(args) != 1:
                    raise ValueError("KEYS requires 1 argument (pattern)")
                matching_keys = self.kv_store.keys(args[0])
                formatted_keys = [self._format_bulk_string(key) for key in matching_keys]
                response = self._format_array(formatted_keys)
            elif command_name == 'FLUSHDB':
                self.kv_store.flushdb()
                response = self._format_simple_string("OK")
            elif command_name == 'INFO':
                info_str = f"# Server\r\nkvlite_version:0.1.0\r\nredis_version:6.0.0\r\nos:Windows\r\narch_bits:64\r\nmultiplexing_api:sockets\r\ngcc_version:9.3.0\r\nprocess_id:{threading.get_ident()}\r\ntcp_port:{self.port}\r\nuptime_in_seconds:{int(time.time() - self._start_time) if hasattr(self, '_start_time') else 0}\r\nconnected_clients:{len(self.clients)}\r\n\r\n# Keyspace\r\ndb0:keys={len(self.kv_store.store)},expires={len(self.kv_store.expirations)}"
                response = self._format_bulk_string(info_str)
            elif command_name == 'AUTH':
                if not self.password:
                    raise ValueError("AUTH called but no password is set on the server.")
                if len(args) != 1 or args[0] != self.password:
                    self._send_error(client_socket, "ERR invalid password")
                    return None # Don't send OK or error twice
                # authenticated = True # This needs to be set for the specific client
                response = self._format_simple_string("OK")
            elif command_name == 'MULTI':
                in_transaction = True
                current_transaction.clear()
                response = self._format_simple_string("OK")
            elif command_name == 'EXEC':
                in_transaction = False
                transaction_responses = []
                for tx_command_name, tx_args in current_transaction:
                    tx_response = self._execute_command(tx_command_name, tx_args, client_socket, [], False) # Recursive call, but without transaction state
                    transaction_responses.append(tx_response)
                response = self._format_array(transaction_responses)
                current_transaction.clear()
            elif command_name == 'DISCARD':
                in_transaction = False
                current_transaction.clear()
                response = self._format_simple_string("OK")
            elif command_name == 'SUBSCRIBE':
                if not args:
                    raise ValueError("SUBSCRIBE requires at least one channel name.")
                with self.pubsub_lock:
                    for channel in args:
                        if channel not in self.pubsub_channels:
                            self.pubsub_channels[channel] = []
                        self.pubsub_channels[channel].append(client_socket)
                # Redis returns an array of ["subscribe", channel_name, num_subscriptions]
                # For simplicity, we'll just return OK for now.
                response = self._format_array([self._format_bulk_string("subscribe"), self._format_bulk_string(args[0]), self._format_integer(1)])
            elif command_name == 'PUBLISH':
                if len(args) != 2:
                    raise ValueError("PUBLISH requires a channel and a message.")
                channel, message = args[0], args[1]
                published_clients = 0
                with self.pubsub_lock:
                    if channel in self.pubsub_channels:
                        for subscriber_socket in self.pubsub_channels[channel]:
                            try:
                                # Format as ["message", channel, message]
                                pubsub_message = self._format_array([
                                    self._format_bulk_string("message"),
                                    self._format_bulk_string(channel),
                                    self._format_bulk_string(message)
                                ])
                                subscriber_socket.sendall(pubsub_message.encode('utf-8'))
                                published_clients += 1
                            except Exception as e:
                                print(f"Error sending pubsub message to client: {e}")
                                # Optionally remove dead subscriber here
                response = self._format_integer(published_clients)
            else:
                self._send_error(client_socket, f"ERR unknown command '{command_name}'")
                return None
        except ValueError as ve:
            self._send_error(client_socket, f"ERR {ve}")
            return None
        except Exception as e:
            self._send_error(client_socket, f"ERR internal server error: {e}")
            return None
        return response

    def _send_error(self, client_socket, message):
        client_socket.sendall(self._format_error(message).encode('utf-8'))

    def _send_simple_string(self, client_socket, message):
        client_socket.sendall(self._format_simple_string(message).encode('utf-8'))

    def _format_simple_string(self, value):
        return f"+{value}\r\n"

    def _format_error(self, message):
        return f"-{message}\r\n"

    def _format_integer(self, value):
        return f":{value}\r\n"

    def _format_bulk_string(self, value):
        if value is None:
            return self._format_null_bulk_string()
        return f"${len(value)}\r\n{value}\r\n"

    def _format_null_bulk_string(self):
        return "$-1\r\n"

    def _format_array(self, elements):
        if elements is None:
            return "*-1\r\n"
        resp_elements = [str(e) for e in elements] # Ensure elements are strings for join
        return f"*{len(resp_elements)}\r\n{''.join(resp_elements)}"


if __name__ == '__main__':
    server = KVLiteServer()
    try:
        server.start()
    except KeyboardInterrupt:
        server.stop()
