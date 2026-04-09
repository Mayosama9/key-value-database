#ifndef CROSS_SOCKET_H
#define CROSS_SOCKET_H

#include <string>
#include <cstring>

#ifdef _WIN32
#include <winsock2.h>
#include <ws2tcpip.h>
#pragma comment(lib, "Ws2_32.lib")
typedef SOCKET SocketType;
#define INVALID_SOCKET_FD INVALID_SOCKET
#else
#include <sys/types.h>
#include <sys/socket.h>
#include <arpa/inet.h>
#include <netdb.h>
#include <unistd.h>
typedef int SocketType;
#define INVALID_SOCKET_FD -1
#endif

// Initialize (only needed on Windows)
inline void cross_init()
{
#ifdef _WIN32
    static bool initialized = false;
    if (!initialized)
    {
        WSADATA wsaData;
        WSAStartup(MAKEWORD(2, 2), &wsaData);
        initialized = true;
    }
#endif
}

// Cleanup (only needed on Windows)
inline void cross_cleanup()
{
#ifdef _WIN32
    WSACleanup();
#endif
}

inline SocketType cross_socket()
{
    cross_init();
    return socket(AF_INET, SOCK_STREAM, 0);
}

inline bool cross_bind(SocketType sockfd, int port)
{
    sockaddr_in addr{};
    addr.sin_family = AF_INET;
    addr.sin_addr.s_addr = INADDR_ANY;
    addr.sin_port = htons(port);
    return bind(sockfd, (sockaddr *)&addr, sizeof(addr)) == 0;
}

inline bool cross_listen(SocketType sockfd, int backlog)
{
    return listen(sockfd, backlog) == 0;
}

inline SocketType cross_accept(SocketType sockfd)
{
    sockaddr_in client_addr{};
    socklen_t len = sizeof(client_addr);
    return accept(sockfd, (sockaddr *)&client_addr, &len);
}

inline bool cross_connect(SocketType sockfd, const std::string &host, int port)
{
    sockaddr_in addr{};
    addr.sin_family = AF_INET;
    addr.sin_port = htons(port);
    if (inet_pton(AF_INET, host.c_str(), &addr.sin_addr) <= 0)
    {
        return false;
    }
    return connect(sockfd, (sockaddr *)&addr, sizeof(addr)) == 0;
}

inline int cross_send(SocketType sockfd, const char *data, int len)
{
#ifdef _WIN32
    return send(sockfd, data, len, 0);
#else
    return send(sockfd, data, len, MSG_NOSIGNAL);
#endif
}

inline int cross_recv(SocketType sockfd, char *buffer, int len)
{
    return recv(sockfd, buffer, len, 0);
}

inline void cross_close(SocketType sockfd)
{
#ifdef _WIN32
    closesocket(sockfd);
#else
    close(sockfd);
#endif
}

#endif // CROSS_SOCKET_H
