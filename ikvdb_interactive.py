#!/usr/bin/env python3
"""
Interactive IKVDB Client - Redis-like CLI (Separate Shell)
"""
import socket
import sys
import subprocess
import os
import threading
import time

class IKVDBShell:
    def __init__(self, host='localhost', port=6379):
        self.host = host
        self.port = port
        self.client = IKVDBClient(host, port)
        self.shell_process = None
        self.running = False
    
    def start_shell(self):
        """Start a separate shell process for the Redis CLI"""
        if os.name == 'nt':  # Windows
            # Create a new command prompt window
            cmd = f'start "IKVDB Redis CLI" cmd /k "python "{__file__}" --shell-mode"'
            subprocess.run(cmd, shell=True)
        else:  # Unix-like systems
            # Create a new terminal window
            terminals = ['gnome-terminal', 'xterm', 'konsole', 'terminal']
            for term in terminals:
                try:
                    subprocess.run([term, '--', 'python3', __file__, '--shell-mode'])
                    break
                except FileNotFoundError:
                    continue
    
    def run_shell_mode(self):
        """Run the interactive shell in shell mode"""
        # Set window title
        if os.name == 'nt':
            os.system('title IKVDB Redis CLI')
        else:
            print('\033]0;IKVDB Redis CLI\007', end='')
        
        print("IKVDB Interactive Redis CLI")
        print("=" * 30)
        print(f"Connecting to {self.host}:{self.port}...")
        
        if not self.client.connect():
            print("Error: Could not connect to IKVDB server")
            print("Make sure your server is running: ./ikvdb.exe")
            input("\nPress Enter to close this window...")
            return 1
        
        print("Connected to IKVDB server!")
        print("Type 'help' for available commands, 'quit' to exit")
        print("This is running in a separate shell window.")
        print("")
        
        self.running = True
        try:
            while self.running:
                try:
                    cmd = input(f"ikvdb:{self.port}> ").strip()
                    
                    if not cmd:
                        continue
                    elif cmd.lower() in ['quit', 'exit']:
                        break
                    elif cmd.lower() == 'help':
                        show_help()
                        continue
                    elif cmd.lower() == 'clear':
                        os.system('cls' if os.name == 'nt' else 'clear')
                        continue
                    elif cmd.lower() == 'close':
                        print("Closing Redis CLI shell...")
                        break
                    
                    # Parse command
                    parts = self._parse_command(cmd)
                    
                    if not parts:
                        continue
                    
                    # Send command and show response
                    response = self.client.send_command(*parts)
                    if response:
                        formatted = self.client.format_response(response)
                        print(formatted)
                    
                except KeyboardInterrupt:
                    print("\nUse 'quit' to exit or 'close' to close this shell")
                except EOFError:
                    break
                    
        finally:
            self.client.close()
            print("\nShell closed. Goodbye!")
            if os.name == 'nt':
                input("Press Enter to close this window...")
        
        return 0
    
    def _parse_command(self, cmd):
        """Parse command with quote handling"""
        parts = []
        current = ""
        in_quotes = False
        
        for char in cmd:
            if char == '"' and not in_quotes:
                in_quotes = True
            elif char == '"' and in_quotes:
                in_quotes = False
                parts.append(current)
                current = ""
            elif char == ' ' and not in_quotes:
                if current:
                    parts.append(current)
                    current = ""
            else:
                current += char
        
        if current:
            parts.append(current)
        
        return parts

class IKVDBClient:
    def __init__(self, host='localhost', port=6379):
        self.host = host
        self.port = port
        self.socket = None
        self.connected = False
    
    def connect(self):
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.host, self.port))
            self.connected = True
            return True
        except Exception as e:
            print(f"Connection failed: {e}")
            return False
    
    def send_command(self, *args):
        if not self.connected:
            return None
        
        # Build RESP command
        resp = f"*{len(args)}\r\n"
        for arg in args:
            resp += f"${len(str(arg))}\r\n{arg}\r\n"
        
        try:
            self.socket.send(resp.encode())
            response = self.socket.recv(4096).decode()
            return response
        except Exception as e:
            print(f"Error: {e}")
            return None
    
    def format_response(self, response):
        if not response:
            return "(error) No response"
        
        if response.startswith('+'):
            # Simple string
            return response[1:].strip()
        elif response.startswith('$'):
            # Bulk string
            lines = response.split('\r\n')
            length = int(lines[0][1:])
            if length == -1:
                return "(nil)"
            return f'"{lines[1]}"'
        elif response.startswith(':'):
            # Integer
            return f"(integer) {response[1:].strip()}"
        elif response.startswith('*'):
            # Array
            lines = response.split('\r\n')
            count = int(lines[0][1:])
            if count == -1:
                return "(nil)"
            
            result = []
            i = 1
            for idx in range(count):
                if i < len(lines) and lines[i].startswith('$'):
                    length = int(lines[i][1:])
                    if i + 1 < len(lines):
                        result.append(f'{idx + 1}) "{lines[i + 1]}"')
                        i += 2
                    else:
                        i += 1
                else:
                    i += 1
            return '\n'.join(result)
        elif response.startswith('-'):
            # Error
            return f"(error) {response[1:].strip()}"
        else:
            return response.strip()
    
    def close(self):
        if self.socket:
            self.socket.close()
            self.connected = False

def show_help():
    print("\nAvailable commands:")
    print("  String operations:")
    print("    SET key value       - Store key-value pair")
    print("    GET key             - Get value by key") 
    print("    INCR key            - Increment numeric value")
    print("    ECHO message        - Echo back message")
    print("")
    print("  List operations:")
    print("    RPUSH key item...   - Push items to right of list")
    print("    LPUSH key item...   - Push items to left of list")
    print("    LPOP key            - Pop item from left")
    print("    LRANGE key start end - Get range of list items")
    print("    LLEN key            - Get list length")
    print("")
    print("  Utility:")
    print("    TYPE key            - Get data type")
    print("    INFO                - Server information") 
    print("")
    print("  Transactions:")
    print("    MULTI               - Start transaction")
    print("    EXEC                - Execute transaction")
    print("    DISCARD             - Cancel transaction")
    print("")
    print("  Control:")
    print("    help                - Show this help")
    print("    quit/exit           - Exit client")
    print("    clear               - Clear screen")
    print("")

def show_help():
    print("\nAvailable commands:")
    print("  String operations:")
    print("    SET key value       - Store key-value pair")
    print("    GET key             - Get value by key") 
    print("    INCR key            - Increment numeric value")
    print("    ECHO message        - Echo back message")
    print("")
    print("  List operations:")
    print("    RPUSH key item...   - Push items to right of list")
    print("    LPUSH key item...   - Push items to left of list")
    print("    LPOP key            - Pop item from left")
    print("    LRANGE key start end - Get range of list items")
    print("    LLEN key            - Get list length")
    print("")
    print("  Utility:")
    print("    TYPE key            - Get data type")
    print("    INFO                - Server information") 
    print("")
    print("  Transactions:")
    print("    MULTI               - Start transaction")
    print("    EXEC                - Execute transaction")
    print("    DISCARD             - Cancel transaction")
    print("")
    print("  Shell Control:")
    print("    help                - Show this help")
    print("    quit/exit           - Exit client")
    print("    close               - Close this shell window")
    print("    clear               - Clear screen")
    print("")

def main():
    # Check if running in shell mode
    if len(sys.argv) > 1 and sys.argv[1] == '--shell-mode':
        shell = IKVDBShell()
        return shell.run_shell_mode()
    
    # Main menu for choosing mode
    print("IKVDB Interactive Client")
    print("=" * 25)
    print("Choose your preferred mode:")
    print("1. Run in current terminal (legacy mode)")
    print("2. Open separate shell window (recommended)")
    print("")
    
    while True:
        try:
            choice = input("Enter your choice (1 or 2): ").strip()
            if choice == '1':
                return run_legacy_mode()
            elif choice == '2':
                shell = IKVDBShell()
                shell.start_shell()
                print("Opening Redis CLI in a separate shell window...")
                print("You can now use the original terminal for other tasks.")
                return 0
            else:
                print("Invalid choice. Please enter 1 or 2.")
        except KeyboardInterrupt:
            print("\nExiting...")
            return 0
        except EOFError:
            return 0

def run_legacy_mode():
    """Original single-terminal mode"""
    print("\nRunning in legacy mode (current terminal)")
    print("=" * 40)
    print(f"Connecting to localhost:6379...")
    
    client = IKVDBClient()
    if not client.connect():
        print("Error: Could not connect to IKVDB server")
        print("Make sure your server is running: ./ikvdb.exe")
        return 1
    
    print("Connected to IKVDB server!")
    print("Type 'help' for available commands, 'quit' to exit")
    print("")
    
    try:
        while True:
            try:
                cmd = input("ikvdb:6379> ").strip()
                
                if not cmd:
                    continue
                elif cmd.lower() in ['quit', 'exit']:
                    break
                elif cmd.lower() == 'help':
                    show_help()
                    continue
                elif cmd.lower() == 'clear':
                    os.system('cls' if os.name == 'nt' else 'clear')
                    continue
                
                # Parse command
                parts = []
                current = ""
                in_quotes = False
                
                for char in cmd:
                    if char == '"' and not in_quotes:
                        in_quotes = True
                    elif char == '"' and in_quotes:
                        in_quotes = False
                        parts.append(current)
                        current = ""
                    elif char == ' ' and not in_quotes:
                        if current:
                            parts.append(current)
                            current = ""
                    else:
                        current += char
                
                if current:
                    parts.append(current)
                
                if not parts:
                    continue
                
                # Send command and show response
                response = client.send_command(*parts)
                if response:
                    formatted = client.format_response(response)
                    print(formatted)
                
            except KeyboardInterrupt:
                print("\nUse 'quit' to exit")
            except EOFError:
                break
                
    finally:
        client.close()
        print("\nGoodbye!")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
