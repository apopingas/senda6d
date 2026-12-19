import Darwin
import Foundation

struct DiscoveredServer: Equatable {
    let ip: String
    let port: UInt16
    let hostname: String
}

/// Auto-descubrimiento bajo demanda vía UDP broadcast en el puerto 9001.
/// Solo se ejecuta cuando el usuario pulsa AUTO; cero consumo en reposo o streaming.
enum LANDiscovery {
    static let discoveryPort: UInt16 = 9001
    private static let discoverPayload = "BCAM_DISCOVER"
    private static let beaconPrefix = "BCAM_BEACON"

    static func findBlenderServer(
        timeoutSeconds: Double = 2.5,
        completion: @escaping (DiscoveredServer?) -> Void
    ) {
        DispatchQueue.global(qos: .userInitiated).async {
            let result = performSearch(timeoutSeconds: timeoutSeconds)
            DispatchQueue.main.async {
                completion(result)
            }
        }
    }

    private static func performSearch(timeoutSeconds: Double) -> DiscoveredServer? {
        let fd = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP)
        guard fd >= 0 else { return nil }
        defer { close(fd) }

        var yes: Int32 = 1
        setsockopt(fd, SOL_SOCKET, SO_BROADCAST, &yes, socklen_t(MemoryLayout<Int32>.size))
        setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &yes, socklen_t(MemoryLayout<Int32>.size))

        var tv = timeval(tv_sec: 0, tv_usec: 350_000)
        setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &tv, socklen_t(MemoryLayout<timeval>.size))

        var bindAddr = sockaddr_in()
        bindAddr.sin_len = UInt8(MemoryLayout<sockaddr_in>.size)
        bindAddr.sin_family = sa_family_t(AF_INET)
        bindAddr.sin_port = discoveryPort.bigEndian
        bindAddr.sin_addr = in_addr(s_addr: INADDR_ANY.bigEndian)

        let bindResult = withUnsafePointer(to: &bindAddr) {
            $0.withMemoryRebound(to: sockaddr.self, capacity: 1) {
                bind(fd, $0, socklen_t(MemoryLayout<sockaddr_in>.size))
            }
        }
        // Si el puerto 9001 está ocupado localmente, continuamos con puerto efímero
        _ = bindResult

        var bcastAddr = sockaddr_in()
        bcastAddr.sin_len = UInt8(MemoryLayout<sockaddr_in>.size)
        bcastAddr.sin_family = sa_family_t(AF_INET)
        bcastAddr.sin_port = discoveryPort.bigEndian
        bcastAddr.sin_addr = in_addr(s_addr: INADDR_BROADCAST.bigEndian)

        let reqBytes = Array(discoverPayload.utf8)
        _ = reqBytes.withUnsafeBytes { raw in
            withUnsafePointer(to: &bcastAddr) {
                $0.withMemoryRebound(to: sockaddr.self, capacity: 1) {
                    sendto(fd, raw.baseAddress, raw.count, 0, $0, socklen_t(MemoryLayout<sockaddr_in>.size))
                }
            }
        }

        let deadline = Date().addingTimeInterval(timeoutSeconds)
        var recvBuf = [UInt8](repeating: 0, count: 256)

        while Date() < deadline {
            var senderAddr = sockaddr_in()
            var senderLen = socklen_t(MemoryLayout<sockaddr_in>.size)
            let received = withUnsafeMutablePointer(to: &senderAddr) {
                $0.withMemoryRebound(to: sockaddr.self, capacity: 1) {
                    recvfrom(fd, &recvBuf, recvBuf.count, 0, $0, &senderLen)
                }
            }
            guard received > 0 else { continue }

            let data = Data(recvBuf.prefix(received))
            guard let text = String(data: data, encoding: .utf8)?.trimmingCharacters(in: .whitespacesAndNewlines) else {
                continue
            }
            let parts = text.split(separator: "|", maxSplits: 3, omittingEmptySubsequences: false)
            guard parts.count >= 4, parts[0] == beaconPrefix, let port = UInt16(parts[2]) else {
                continue
            }

            var ipBuf = [CChar](repeating: 0, count: Int(INET_ADDRSTRLEN))
            var addrCopy = senderAddr.sin_addr
            guard inet_ntop(AF_INET, &addrCopy, &ipBuf, socklen_t(INET_ADDRSTRLEN)) != nil else {
                continue
            }
            let ip = String(cString: ipBuf)
            let hostname = String(parts[3])
            return DiscoveredServer(ip: ip, port: port, hostname: hostname)
        }
        return nil
    }
}
