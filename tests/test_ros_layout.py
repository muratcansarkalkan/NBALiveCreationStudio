# SPDX-License-Identifier: GPL-3.0-only
import unittest
from nba_live_studio.converter import ros_reader as reader


def utf16_fixture():
    buf = bytearray(0xF0000)
    for i in range(30):
        bit = reader.UTF16_TEAMS_START_BYTE * 8 + i * reader.TEAM_RECORD_BITS + 25
        for j in range(7):
            buf[(bit+j)//8] |= ((i >> (6-j)) & 1) << (7-(bit+j)%8)
    buf.extend(b'\x01\x2f\0\0' + 'Alias\0Nets\0'.encode('utf-16-be'))
    buf.extend(b'\x01\x30\0\0' + 'Carter-Williams\0Michael\0'.encode('utf-16-be'))
    p = reader.PLAYER_RECORD_START // 8
    buf[p+4:p+12] = bytes.fromhex('0130000001300010')
    t = reader.UTF16_TEAMS_START_BYTE + 84
    buf[t:t+4] = bytes.fromhex('012f0006')
    return bytes(buf)


class ReaderTests(unittest.TestCase):
    def test_two_pools_and_teams(self):
        data = utf16_fixture()
        self.assertEqual(reader.decode_string(data,0,marker=303),'Alias')
        self.assertEqual(reader.decode_string(data,6,marker=303),'Nets')
        self.assertEqual(reader.decode_string(data,11,marker=303),'')
        self.assertEqual(reader.decode_team(data,0)['Name'],'Nets')
        self.assertEqual(reader.decode_team(data,29)['ID'],29)
        player = reader.decode_player(data,0)
        self.assertEqual((player['First_Name'],player['Last_Name']),('Michael','Carter-Williams'))

    def test_packed_and_same_header_cache(self):
        sig = reader._STRING_POOL_SIGNATURE
        for pad in (4,8,4):
            data = bytes(pad) + sig + bytes(8-pad)
            self.assertEqual(reader.find_string_pool_base(data),pad)
            self.assertEqual(reader.decode_string(data,16),'Michael')
            self.assertEqual(reader._layout(data).teams,0xDA4C8)

    def test_invalid_layout(self):
        with self.assertRaises(ValueError):
            reader.find_string_pool_base(bytes(300))
        with self.assertRaises(ValueError):
            reader.find_string_pool_base(utf16_fixture()[1:])
