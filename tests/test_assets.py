# SPDX-License-Identifier: GPL-3.0-only
import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import struct
import numpy as np
from nba_live_studio import ea
from nba_live_studio.assets import AssetStore,Archive,safe_relative
from nba_live_studio.diagnostics import resign_range,describe
from nba_live_studio.roster import Roster
from fixtures import roster_fixture
from asset_fixtures import big,compressed_literals,scene,fsh


class DecoderTests(unittest.TestCase):
    def test_apt5_portrait_preserves_canvas_and_placement(self):
        source = scene()
        self.assertIn(b'Apt Data:7\x1a', source)
        portrait = source.replace(b'Apt Data:7\x1a', b'Apt Data:5\x1a')
        pixels = ea.render_big(portrait, portrait=True).rgba
        self.assertEqual(pixels.shape, (128, 128, 4))
        np.testing.assert_array_equal(pixels, ea.render_big(source, portrait=True).rgba)
        with self.assertRaisesRegex(ea.AssetError, 'Unsupported APT signature'):
            ea.render_big(portrait.replace(b'Apt Data:5\x1a', b'Apt Data:5\x00'), portrait=True)

    def test_refpack_literals_and_size_prefix(self):
        for count in [1,3,4,112,113,300]:
            data=bytes(i%256 for i in range(count));compressed=compressed_literals(data)
            self.assertEqual(ea.decompress(compressed),data);self.assertEqual(ea.decompress(b'\0\0\0\0'+compressed),data)
    def test_refpack_backreference(self):self.assertEqual(ea.decompress(b'\x10\xfb\0\0\6\x03\x02abc'),b'abcabc')
    def test_refpack_rejects_bad_reference(self):
        with self.assertRaises(ea.AssetError):ea.decompress(b'\x10\xfb\0\0\3\0\x80')
    def test_big_compressed_entries(self):self.assertEqual(ea.unpack_big(big({'asset.big':compressed_literals(b'hello')}))['asset.big'],b'hello')
    def test_big_bounds(self):
        data=bytearray(big({'a':b'123'}));struct.pack_into('>I',data,16,99999)
        with self.assertRaises(ea.AssetError):ea.archive_entries(data)
    def test_fsh_bgra_order(self):
        texture=ea.parse_fsh(fsh())[0];self.assertEqual(texture.rgba[0,0].tolist(),[240,90,30,128])
    def test_dxt1_red(self):
        payload=struct.pack('<HHI',0xf800,0,0);result=ea.decode_pixels(payload,4,4,0x60);self.assertTrue((result==[255,0,0,255]).all())
    def test_dxt3_alpha(self):
        payload=bytes([0x88])*8+struct.pack('<HHI',0xf800,0,0);result=ea.decode_pixels(payload,4,4,0x61);self.assertTrue((result[:,:,3]==136).all())
    def test_dxt5_alpha(self):
        payload=bytes([128,0])+bytes(6)+struct.pack('<HHI',0xf800,0,0);result=ea.decode_pixels(payload,4,4,0x62);self.assertTrue((result==[255,0,0,128]).all())
    def test_portrait_keeps_canvas_and_offset(self):
        result=ea.render_big(scene(),True).rgba;self.assertEqual(result.shape,(128,128,4));self.assertEqual(result[30,20].tolist(),[240,90,30,128]);self.assertEqual(result[29,20,3],0);self.assertEqual(result[62,52,3],0);self.assertEqual(np.count_nonzero(result[:,:,3]),32*32)
    def test_translucent_quad_has_no_diagonal_seam(self):
        result=ea.render_big(scene(),True).rgba;self.assertTrue((result[30:62,20:52,3]==128).all())
    def test_thumbnail_is_cropped_separately(self):self.assertEqual(ea.render_big(scene(),False).rgba.shape,(32,32,4))
    def test_untextured_scene_can_omit_fsh(self):
        from asset_fixtures import apt,ebo
        movie,constants=apt();movie=bytearray(movie);struct.pack_into('<I',movie,128,0)
        package=big({'color.apt':bytes(movie),'color.const':constants,'color.ebo':ebo()})
        result=ea.render_big(package,True).rgba
        self.assertEqual(result[30,20].tolist(),[255,255,255,255])
    def test_parent_transform(self):
        result=ea.render_big(scene(nested=True),True).rgba;self.assertEqual(result[31,25,3],128);self.assertEqual(result[30,25,3],0);self.assertEqual(np.count_nonzero(result[:,:,3]),64*64)
    def test_no_automatic_fit_for_offscreen_portrait(self):
        with self.assertRaisesRegex(ea.AssetError,'No visible pixels'):ea.render_big(scene(offscreen=True),True)
    def test_frame_removal(self):
        self.assertEqual(ea.render_big(scene(remove_frame=True),True,0).rgba.shape,(128,128,4))
        with self.assertRaises(ea.AssetError):ea.render_big(scene(remove_frame=True),True,1)
    def test_sprite_cycle(self):
        with self.assertRaisesRegex(ea.AssetError,'Cyclic'):ea.render_big(scene(nested=True,cycle=True),True)
    def test_alpha_compositing(self):
        destination=np.array([[[0,0,255,255]]],dtype=np.uint8);ea.over(destination,np.array([[[255,0,0,128]]],dtype=np.uint8));self.assertEqual(destination[0,0].tolist(),[128,0,127,255])


class ManagementTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);(self.root/'FE').mkdir();self.data=scene();self.name='plyrprts~test.big';self.viv=self.root/'FE'/'PLYRPRTS.VIV';self.viv.write_bytes(big({self.name:compressed_literals(self.data)}));self.store=AssetStore(self.root)
    def tearDown(self):self.temp.cleanup()
    def test_case_insensitive_viv_and_override_order(self):
        self.assertIsNotNone(self.store.resolve(self.name,'plyrprts.viv').entry)
        (self.root/'nba').mkdir();(self.root/'nba'/self.name).write_bytes(self.data);self.assertIn('nba',self.store.resolve(self.name,'plyrprts.viv').origin)
        (self.root/'SGSM').mkdir();(self.root/'SGSM'/self.name.upper()).write_bytes(self.data);self.assertIn('SGSM',self.store.resolve(self.name,'plyrprts.viv').origin)
    def test_override_leaves_viv_unchanged(self):
        before=self.viv.read_bytes();ref=self.store.resolve(self.name,'plyrprts.viv');target,backup=self.store.create_override(ref,'plyrprts.viv');self.assertEqual(target.read_bytes(),self.data);self.assertIsNone(backup);self.assertEqual(self.viv.read_bytes(),before);self.assertIsNone(self.store.resolve(self.name,'plyrprts.viv').entry)
    def test_replacement_targets_active_sgsm_and_backs_up(self):
        (self.root/'sgsm').mkdir();target=self.root/'sgsm'/self.name;target.write_bytes(self.data);replacement=scene(nested=True)
        path,backup=self.store.install(self.name,replacement,'plyrprts.viv');self.assertEqual(path,target);self.assertEqual(target.read_bytes(),replacement);self.assertEqual(backup.read_bytes(),self.data)
    def test_invalid_import_does_not_replace(self):
        target,_=self.store.install(self.name,self.data,'plyrprts.viv');before=target.read_bytes()
        with self.assertRaises(ea.AssetError):self.store.install(self.name,b'bad','plyrprts.viv')
        self.assertEqual(target.read_bytes(),before)
    def test_failed_write_preserves_active_file(self):
        target,_=self.store.install(self.name,self.data,'plyrprts.viv')
        with patch('nba_live_studio.assets.os.replace',side_effect=OSError('test failure')):
            with self.assertRaises(OSError):self.store.install(self.name,scene(nested=True),'plyrprts.viv')
        self.assertEqual(target.read_bytes(),self.data)
    def test_cache_invalidation_after_replacement(self):
        ref=self.store.resolve(self.name,'plyrprts.viv');first=self.store.render(ref,True);self.store.install(self.name,scene(nested=True),'plyrprts.viv');second=self.store.render(self.store.resolve(self.name,'plyrprts.viv'),True);self.assertEqual(first.rgba[30,20,3],128);self.assertEqual(second.rgba[30,20,3],0)
    def test_export_archive_and_reject_traversal(self):
        destination=self.root/'output';paths=Archive(self.viv).extract_all(destination);self.assertEqual(paths[0].read_bytes(),self.data)
        malicious=self.root/'bad.viv';malicious.write_bytes(big({'../outside':b'bad'}))
        with self.assertRaises(ea.AssetError):Archive(malicious).extract_all(self.root/'bad_output')
        self.assertFalse((self.root/'outside').exists())
    def test_uniform_lookup(self):
        folder=self.root/'sgsm'/'uniforms';folder.mkdir(parents=True);texture=fsh(name='buni');(folder/'bosthome.viv').write_bytes(big({'bosthome.fsh':texture}));ref=self.store.resolve('bosthome.fsh','bosthome.viv',True);self.assertEqual(self.store.render(ref,texture='buni').rgba.shape,(2,2,4))


class DiagnosticTests(unittest.TestCase):
    def test_unset_and_boundaries(self):
        self.assertIsNone(resign_range(50,0,0,0));self.assertEqual(resign_range(91,1000,3,0),(3240,3300));self.assertEqual(resign_range(39,1000,3,0),(2640,2700))
    def test_negative_salary_is_error(self):
        with self.assertRaises(ValueError):resign_range(50,-1,1,0)
    def test_readable_unset_player(self):
        from datetime import date
        with tempfile.TemporaryDirectory() as folder:
            roster=Roster(roster_fixture(folder));roster.tables['players.dbf'].set(0,'PREF_LEN',0);text=describe(roster,0,None,None,date(2005,10,1));self.assertIn('No contract expectation',text);self.assertNotIn('\\u',text);self.assertNotIn('"unavailable"',text)

class ClassicFshTests(unittest.TestCase):
    def image(self,code=0x7d,payload=None,width=2,height=2):
        if payload is None:payload=bytes([30,90,240,128])*width*height
        header=bytearray(40);header[:4]=b'SHPI';struct.pack_into('<II',header,4,40+len(payload),1);header[12:16]=b'GIMX';header[16:20]=b'buni';struct.pack_into('<I',header,20,24);header[24]=code;struct.pack_into('<HH',header,28,width,height)
        return bytes(header)+payload
    def test_shpi_bgra_texture(self):
        texture=ea.parse_fsh(self.image())[0];self.assertEqual(texture.name,'buni');self.assertEqual(texture.rgba[0,0].tolist(),[240,90,30,128])
    def test_shpi_dxt1(self):
        texture=ea.parse_fsh(self.image(0x60,struct.pack('<HHI',0xf800,0,0),4,4))[0];self.assertTrue((texture.rgba==[255,0,0,255]).all())
    def test_shpi_refpack_image(self):
        data=bytes([30,90,240,128])*4;texture=ea.parse_fsh(self.image(0xfd,compressed_literals(data)))[0];self.assertEqual(texture.rgba[0,0].tolist(),[240,90,30,128])
    def test_shpi_bad_offset(self):
        data=bytearray(self.image());struct.pack_into('<I',data,20,9999)
        with self.assertRaises(ea.AssetError):ea.parse_fsh(data)
