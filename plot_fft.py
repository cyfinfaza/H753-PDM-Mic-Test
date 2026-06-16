import serial
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import struct
import argparse
import collections

# Configuration based on STM32 settings
SAMPLE_RATE = 160000 
HISTORY_SIZE = 1024 
HOP_SIZE = 1024 # No overlap for 100% coverage without redundancy
SPECTROGRAM_DEPTH = 300 

def main():
    parser = argparse.ArgumentParser(description='Gapless High-speed FFT and Spectrogram.')
    parser.add_argument('port', help='Serial port (e.g., COM3)')
    parser.add_argument('--baud', type=int, default=2000000, help='Baud rate (default: 2000000)')
    args = parser.parse_args()

    try:
        ser = serial.Serial(args.port, args.baud, timeout=0) # Non-blocking
    except Exception as e:
        print(f"Error opening serial port: {e}")
        return

    # Raw byte buffer to store data between frames
    byte_buffer = bytearray()
    
    # Sample buffer for the current FFT window
    sample_queue = collections.deque(maxlen=HISTORY_SIZE)
    sample_queue.extend([0] * HISTORY_SIZE)

    # Spectrogram storage
    num_freq_bins = HISTORY_SIZE // 2 + 1
    spectrogram_data = np.zeros((SPECTROGRAM_DEPTH, num_freq_bins))

    # Setup Plots
    fig, (ax_fft, ax_spec) = plt.subplots(2, 1, figsize=(12, 10), gridspec_kw={'height_ratios': [1, 2]})
    
    x_freq = np.fft.rfftfreq(HISTORY_SIZE, 1/SAMPLE_RATE)
    line, = ax_fft.plot(x_freq, np.zeros(len(x_freq)), lw=1, color='cyan')

    ax_fft.set_facecolor('black')
    ax_fft.set_xlim(1000, SAMPLE_RATE // 2)
    ax_fft.set_ylim(80, 260) 
    ax_fft.grid(True, color='gray', linestyle='--', alpha=0.5)

    im = ax_spec.imshow(spectrogram_data, aspect='auto', origin='lower',
                        extent=[0, SAMPLE_RATE // 2, 0, SPECTROGRAM_DEPTH],
                        cmap='magma', vmin=120, vmax=250) 
    ax_spec.set_xlim(1000, SAMPLE_RATE // 2)
    ax_spec.set_xlabel('Frequency (Hz)')
    ax_spec.set_ylabel('History (Slices)')

    plt.tight_layout()

    window = np.hanning(HISTORY_SIZE)

    def update(frame):
        nonlocal spectrogram_data, byte_buffer
        
        # 1. Read all available data from serial
        try:
            if ser.in_waiting > 0:
                byte_buffer.extend(ser.read(ser.in_waiting))
        except Exception:
            pass

        # 2. Process all complete blocks of samples to ensure 100% coverage
        # Each block is 1024 samples * 4 bytes = 4096 bytes
        block_size_bytes = HOP_SIZE * 4
        new_fft_logs = []

        while len(byte_buffer) >= block_size_bytes:
            # Extract one block
            block = byte_buffer[:block_size_bytes]
            byte_buffer = byte_buffer[block_size_bytes:]
            
            # Convert to samples
            samples = struct.unpack(f"<{HOP_SIZE}i", block)
            
            # Run FFT
            # Since HOP_SIZE == HISTORY_SIZE, we just use the block
            fft_data = np.abs(np.fft.rfft(np.array(samples) * window))
            fft_log = 20 * np.log10(fft_data + 1)
            new_fft_logs.append(fft_log)

        # 3. Update Visuals
        if new_fft_logs:
            # Update the line plot with the absolute latest FFT result
            line.set_ydata(new_fft_logs[-1])
            
            # Update the spectrogram with all new blocks
            num_new = len(new_fft_logs)
            if num_new >= SPECTROGRAM_DEPTH:
                # If we got more data than the screen can show, just take the latest slice
                spectrogram_data = np.array(new_fft_logs[-SPECTROGRAM_DEPTH:])
            else:
                # Roll and insert all new blocks
                spectrogram_data = np.roll(spectrogram_data, -num_new, axis=0)
                spectrogram_data[-num_new:, :] = np.array(new_fft_logs)
            
            im.set_array(spectrogram_data)
        
        return line, im

    ani = FuncAnimation(fig, update, interval=10, blit=True)
    plt.show()
    ser.close()

if __name__ == '__main__':
    main()
