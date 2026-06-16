import serial
import struct
import sys
import argparse
import time

def main():
    parser = argparse.ArgumentParser(description='Ingest raw PCM data from serial port.')
    parser.add_argument('port', help='Serial port (e.g., COM3 or /dev/ttyUSB0)')
    parser.add_argument('output', help='Output raw PCM file path')
    parser.add_argument('--baud', type=int, default=2000000, help='Baud rate (default: 2000000)')
    args = parser.parse_args()

    print(f"Opening {args.port} at {args.baud} baud...")
    try:
        ser = serial.Serial(args.port, args.baud, timeout=1)
    except Exception as e:
        print(f"Error opening serial port: {e}")
        return

    print(f"Writing data to {args.output}...")
    print("Press Ctrl+C to stop.")

    try:
        with open(args.output, 'wb') as f:
            total_bytes = 0
            start_time = time.time()
            prev_time = start_time
            while True:
                # Read data in chunks
                data = ser.read(4096)
                if data:
                    f.write(data)
                    total_bytes += len(data)
                    current_time = time.time()
                    elapsed = current_time - start_time
                    time_delta = current_time - prev_time
                    prev_time = current_time
                    
                    # Adaptively choose units for data collected
                    if total_bytes >= 1024 * 1024:
                        size_str = f"{total_bytes / (1024 * 1024):.2f} MB"
                    else:
                        size_str = f"{total_bytes / 1024:.2f} KB"
                    
                    # Calculate and display data rate in bits/second and instantaneous samples per second
                    if elapsed > 0:
                        byte_rate = total_bytes / elapsed
                        rate_bits = byte_rate * 8
                        
                        if rate_bits >= 1024 * 1024:
                            rate_str = f"{rate_bits / (1024 * 1024):.2f} Mbps"
                        else:
                            rate_str = f"{rate_bits / 1024:.2f} Kbps"
                        
                        # Instantaneous samples per second based on current chunk
                        if time_delta > 0:
                            instantaneous_samples_per_sec = (len(data) / time_delta) / 4
                        else:
                            instantaneous_samples_per_sec = 0
                        
                        samples_str = f"{instantaneous_samples_per_sec:.2f} samples/s"
                    else:
                        rate_str = "-- Kbps"
                        samples_str = "-- samples/s"
                    
                    sys.stdout.write(f'\rCollected: {size_str} ({total_bytes:,} bytes) | Rate: {rate_str} | {samples_str}  ')
                    sys.stdout.flush()
    except KeyboardInterrupt:
        print("\nStopping...")
    finally:
        ser.close()
        print("Done.")

if __name__ == '__main__':
    main()
