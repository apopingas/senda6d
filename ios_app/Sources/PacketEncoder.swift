import Foundation
import simd

/// Protocolo binario fijo de 52 bytes en formato Little-Endian (<4sBBHId3f4ff).
/// Sin serialización JSON ni asignaciones por fotograma.
struct VCamPacketEncoder {
    static let packetSize = 52
    static let version: UInt8 = 1

    static let flagRec: UInt8 = 0x01
    static let flagClutch: UInt8 = 0x02
    static let flagRecenter: UInt8 = 0x04
    static let flagPlayToggle: UInt8 = 0x08

    // Buffer estático reutilizable de exactamente 52 bytes.
    private var buffer = Data(count: VCamPacketEncoder.packetSize)

    init() {
        buffer[0] = 0x42 // 'B'
        buffer[1] = 0x43 // 'C'
        buffer[2] = 0x41 // 'A'
        buffer[3] = 0x4D // 'M'
        buffer[4] = VCamPacketEncoder.version
        buffer[5] = 0
        buffer[6] = 0 // reserved low
        buffer[7] = 0 // reserved high
    }

    mutating func encode(
        seq: UInt32,
        timestamp: Double,
        position: SIMD3<Float>,
        rotation: simd_quatf,
        flags: UInt8,
        focalMM: Float = 0.0
    ) -> Data {
        buffer.withUnsafeMutableBytes { raw in
            guard let ptr = raw.baseAddress else { return }

            ptr.storeBytes(of: flags, toByteOffset: 5, as: UInt8.self)
            ptr.storeBytes(of: UInt16(0).littleEndian, toByteOffset: 6, as: UInt16.self)
            ptr.storeBytes(of: seq.littleEndian, toByteOffset: 8, as: UInt32.self)
            ptr.storeBytes(of: timestamp.bitPattern.littleEndian, toByteOffset: 12, as: UInt64.self)

            ptr.storeBytes(of: position.x.bitPattern.littleEndian, toByteOffset: 20, as: UInt32.self)
            ptr.storeBytes(of: position.y.bitPattern.littleEndian, toByteOffset: 24, as: UInt32.self)
            ptr.storeBytes(of: position.z.bitPattern.littleEndian, toByteOffset: 28, as: UInt32.self)

            ptr.storeBytes(of: rotation.imag.x.bitPattern.littleEndian, toByteOffset: 32, as: UInt32.self)
            ptr.storeBytes(of: rotation.imag.y.bitPattern.littleEndian, toByteOffset: 36, as: UInt32.self)
            ptr.storeBytes(of: rotation.imag.z.bitPattern.littleEndian, toByteOffset: 40, as: UInt32.self)
            ptr.storeBytes(of: rotation.real.bitPattern.littleEndian, toByteOffset: 44, as: UInt32.self)

            ptr.storeBytes(of: focalMM.bitPattern.littleEndian, toByteOffset: 48, as: UInt32.self)
        }
        return buffer
    }
}
