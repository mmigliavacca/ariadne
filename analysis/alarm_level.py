"""How loud the alarm of a worn device is 10 m away (SAF-03), in the open and in a narrow tunnel.

Usage: python3 analysis/alarm_level.py
ISO 7731 asks for one of: 15 dB over the noise in dB(A), 10 dB over it in one octave band, 13 dB in one third of an octave.
"""

import math

# A-weighting of the third-octave bands from 25 Hz to 20 kHz, IEC 61672-1
A_WEIGHTS_DB = [-44.7, -39.4, -34.6, -30.2, -26.2, -22.5, -19.1, -16.1, -13.4, -10.9, -8.6, -6.6, -4.8, -3.2, -1.9,
                -0.8, 0.0, 0.6, 1.0, 1.2, 1.3, 1.2, 1.0, 0.5, -0.1, -1.1, -2.5, -4.3, -6.6, -9.3]
THIRD_OCTAVE_MARGIN_DB = 13


def in_the_open_db(level_db, measured_m, distance_m):
    """The level falls by 6 dB each time the distance doubles."""
    return level_db - 20 * math.log10(distance_m / measured_m)


def in_a_tunnel_db(level_db, measured_m, section_m2):
    """All the sound power goes along the two ways of a tunnel whose walls absorb nothing: the most it can be."""
    power_db = level_db + 10 * math.log10(4 * math.pi * measured_m**2)
    return power_db - 10 * math.log10(2 * section_m2)


def third_octave_noise_db(noise_dba):
    """Level in one band of a noise with the same energy in every third of an octave."""
    return noise_dba - 10 * math.log10(sum(10 ** (a / 10) for a in A_WEIGHTS_DB))


def main():
    needed_db = third_octave_noise_db(80) + THIRD_OCTAVE_MARGIN_DB
    print(f"needed in one third of an octave, with 80 dB(A) of noise: {needed_db:.0f} dB")
    for name, level_db, measured_m in (("small buzzer, 84 dB at 0.1 m", 84, 0.1), ("sounder, 95 dB at 0.3 m", 95, 0.3),
                                       ("firefighter alarm, 95 dB at 3 m", 95, 3.0)):
        print(f"{name:32} at 10 m: open {in_the_open_db(level_db, measured_m, 10):.0f} dB, "
              f"tunnel of 1.5 m x 2 m at most {in_a_tunnel_db(level_db, measured_m, 3.0):.0f} dB, "
              f"6 m x 5 m {in_a_tunnel_db(level_db, measured_m, 30.0):.0f} dB")


if __name__ == "__main__":
    main()
