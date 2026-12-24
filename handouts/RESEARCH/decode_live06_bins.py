#!/usr/bin/env python3
"""Decode NBA Live 06 external tuning BINs.

Research target: PC nbalive06.exe SHA-256
4ea37d103ee80cd43d26f5680d6e345dd7be92bfa1d3fa6d31cfa8857161e9dc

This decoder deliberately distinguishes native-confirmed layouts from regions whose
original EA authoring label is not yet proven. It never normalizes or rewrites data.
"""
from pathlib import Path
import argparse, json, struct, hashlib

PLAYER_FIELDS = {
    0x0E:'OVERALL',0x10:'FGPBASE',0x11:'THREEPTBAS',0x12:'FTPBASE',0x13:'DNKABILITY',
    0x14:'STLABILITY',0x15:'BLKABILITY',0x16:'OREABILITY',0x17:'DREABILITY',
    0x18:'BALABILITY',0x19:'OFFABILITY',0x1A:'DEFABILITY',0x1B:'SPEED',0x1C:'QUICK',
    0x1D:'JUMP',0x1E:'DRIBBLE',0x1F:'DSTRENGTH',0x20:'DHARDY',0x21:'DSHOOTRANG',
    0x22:'FATIGUE',0x23:'INSIDESC',0x24:'THREEPTATT',0x56:'SUPERSTAR',
    0x9D:'LEARNING',0x9E:'WORKETHC',0x9F:'BIRDRIGHTS'
}
# Roster-ordering / FSS selector namespace recovered from PC consumers.
SELECTOR = {
    4:'HEIGHT', 5:'WEIGHT', 6:'OVERALL', 7:'FGPBASE', 8:'THREEPTBAS', 9:'FTPBASE',
    10:'INSIDESC',11:'DNKABILITY',12:'STLABILITY',13:'BLKABILITY',14:'DEFABILITY',
    15:'OREABILITY',16:'DREABILITY',17:'BALABILITY',18:'OFFABILITY',19:'DRIBBLE',
    20:'QUICK',21:'JUMP',22:'DSTRENGTH',23:'SPEED',24:'FATIGUE',25:'DHARDY'
}
FSS_NAMES=['Highflyer','Playmaker','Power','Outside Scorer','Inside Scorer','3 Point Shooter','Outside Stopper','Inside Stopper']
FSS_BITS=[4,1,32,2,64,8,16,128]
ORDER_NAMES=['ORDER_OPTIMAL','ORDER_3_POINT','ORDER_FAST_MAN','ORDER_BIG_MAN','ORDER_FREE_THROW','ORDER_12TH_MAN','ORDER_RELATIVE','PC_EXTRA_DEFENSE_INFERRED']
POSITIONS=['C','PF','SF','SG','PG']

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def s8(x): return x-256 if x>=128 else x
def u16s(b,o,n): return list(struct.unpack_from('<'+'H'*n,b,o))
def matrix(b,o,r,c,signed=False):
    out=[]
    for i in range(r):
        row=list(b[o+i*c:o+(i+1)*c])
        if signed: row=[s8(x) for x in row]
        out.append(row)
    return out

def decode_cashdata(b):
    if len(b)!=673: raise ValueError(f'cashdata.bin expected 673 bytes, got {len(b)}')
    mins=[]
    for i in range(11):
        lo,hi=struct.unpack_from('<HH',b,i*4); mins.append({'years_exp_index':i,'minimum':lo,'maximum':hi})
    # 11 x 20 bytes each, then another 11 x 20.
    rating=matrix(b,0x035,11,20)
    age=matrix(b,0x111,11,20)
    # 20 ages x 3 overall groups x 3 term buckets = 180 bytes.
    term=[]
    p=0x1ED
    for age_i in range(20):
        groups=[]
        for g in range(3):
            groups.append(list(b[p:p+3])); p+=3
        term.append(groups)
    return {
      'size':len(b),'salary_min_max':mins,
      'unresolved_u16_0x02c':struct.unpack_from('<H',b,0x02c)[0],
      'unresolved_u16_0x02e':struct.unpack_from('<H',b,0x02e)[0],
      'position_percentages':list(b[0x030:0x035]),
      'experience_overall_matrix_11x20':rating,
      'experience_age_factor_matrix_11x20':age,
      'preferred_term_weights_age20_overall3_term3':term,
      'notes':['Native annual-salary consumer confirmed. Two u16 values at 0x02C/0x02E remain unlabeled.']
    }

def decode_tradeval(b):
    if len(b)!=395: raise ValueError(f'tradeval.bin expected 395 bytes, got {len(b)}')
    off=list(struct.unpack_from('<18h',b,0x000)); de=list(struct.unpack_from('<18h',b,0x024))
    offs=matrix(b,0x048,5,10,True); defs=matrix(b,0x07A,5,7,True)
    decision=matrix(b,0x09D,11,10)
    return {
      'size':len(b),'offense_thresholds_desc':off,'defense_thresholds_desc':de,
      'offense_selectors_by_position':[{'position':POSITIONS[i],'selectors':r,'names':[SELECTOR.get(x,'SENTINEL' if x==-1 else f'ID_{x}') for x in r]} for i,r in enumerate(offs)],
      'defense_selectors_by_position':[{'position':POSITIONS[i],'selectors':r,'names':[SELECTOR.get(x,'SENTINEL' if x==-1 else f'ID_{x}') for x in r]} for i,r in enumerate(defs)],
      'decision_matrix_11x10':decision,
      'special_vector_11':list(b[0x10B:0x116]),
      'additional_decile_vector_11':list(b[0x116:0x121]),
      'copied_but_semantics_partial_0x121_0x13b':list(b[0x121:0x13C]),
      'not_copied_by_primary_constructor_0x13c_0x18a':list(b[0x13C:]),
      'primary_constructor_copy_size':0x13C,
      'notes':['0x00651A70 proves selectors + descending threshold tiering into OFFVALUE/DEFVALUE 0..17.','Matrix axis semantics beyond known consumers remain unresolved.']
    }

def decode_primacy(b):
    if len(b)!=0xAE: raise ValueError('primacy.bin size mismatch')
    ids=matrix(b,0x70,5,4)
    mods=[list(struct.unpack_from('<4H',b,0x84+i*8)) for i in range(5)]
    return {
      'size':len(b),'layout':'PrimacyData (native/type-layout exact)',
      'primacyTotals':u16s(b,0x00,8),'starterPercents':u16s(b,0x10,8),
      'benchPercents_8x10':matrix(b,0x20,8,10),
      'ratingIds_by_position':[{'position':POSITIONS[i],'ids':ids[i],'names':[SELECTOR.get(x,f'ID_{x}') for x in ids[i]],'mods':mods[i]} for i in range(5)],
      'oneRatingPerHit':b[0xAC],'starterSpreadByFive':b[0xAD]
    }

def decode_lineups(b):
    if len(b)!=1920: raise ValueError('lineups.bin size mismatch')
    groups=[]
    for g in range(8):
      recs=[]
      for i in range(15):
        o=(g*15+i)*16
        bench,pref,second,pen=struct.unpack_from('<4b',b,o)
        checks=[]
        for j in range(3):
            rid,pct=struct.unpack_from('<bb',b,o+4+j*2)
            checks.append({'ratingId':rid,'rating':SELECTOR.get(rid,'UNUSED' if rid==-1 else f'ID_{rid}'),'pct':pct})
        recs.append({'slot':i,'benchIndex':bench,'prefPos':pref,'secondPos':second,'secondPenalty':pen,'ratingChecks':checks,'padding':list(b[o+10:o+16])})
      groups.append({'group':g,'name':ORDER_NAMES[g],'records':recs})
    return {'size':len(b),'record_size':16,'record_count':120,'groups_8x15':groups,
            'notes':['PS2 enum defines seven named orders; PC BIN contains an eighth 15-record group. Its rating pattern is defense-oriented, so name is intentionally marked inferred.']}

def rating_profile(raw):
    return {
      'posMaxMin_5x2':matrix(raw,0,5,2),
      'initRanges_5x3':matrix(raw,0x0A,5,3),
      'envelopeMods_25':[s8(x) for x in raw[0x19:0x32]],
      'envelopeRanges_9x2':matrix(raw,0x32,9,2)
    }

def attrib_profile_pc(raw):
    return {
      'maxHeight':raw[0],'minHeight':raw[1],'maxWeight':raw[2],'minWeight':raw[3],
      'heightPct_3':list(raw[4:7]),'weightPct_3x2':matrix(raw,7,3,2),
      'valueMods_21':list(raw[13:34])
    }

def age_profile(raw):
    return {'initialEnvPct_9':list(raw[:9]),'envModPct_3x5':matrix(raw,9,3,5)}

def decode_offseason(b):
    if len(b)!=2232: raise ValueError('offseasn.bin size mismatch')
    ratings=[rating_profile(b[0x70+i*0x44:0x70+(i+1)*0x44]) for i in range(21)]
    attrs=[attrib_profile_pc(b[0x604+i*0x22:0x604+(i+1)*0x22]) for i in range(5)]
    ages=[age_profile(b[0x6B4+i*0x18:0x6B4+(i+1)*0x18]) for i in range(20)]
    map_pc=[0x10,0x11,0x12,0x23,0x13,0x14,0x15,0x1A,0x16,0x17,0x18,0x19,0x1E,0x1C,0x1D,0x1F,0x1B,0x22,0x20,0x24,0x9D,0x59,0x6E,0x83]
    return {
      'size':len(b),'native_constructor_copy_bytes':2235,
      'consecTable_5x5':matrix(b,0x000,5,5),'varianceTable_5x2':matrix(b,0x019,5,2),
      'zonePosTable_7x5':matrix(b,0x023,7,5),'zonePickTable_7':list(b[0x046:0x04D]),
      'skinToneTable_7x5':matrix(b,0x04D,7,5),
      'padding_0x070_start_gap':list(b[0x070-0x00:0x070]) if False else list(b[0x070-0x00:0x070])[0:0],
      'ratingProfiles_21x0x44':ratings,
      'attribProfiles_PC_5x0x22':attrs,
      'initialAgePct_6':list(b[0x6AE:0x6B4]),
      'ageProfiles_20x0x18':ages,
      'active_tail_0x894_0x8a2':list(b[0x894:0x8A3]),
      'authoring_placeholder_tail_0x8a3_0x8b7':list(b[0x8A3:]),
      'constructor_overwrites_from_object_0x8a7_file_0x8a3_with_field_map':[{'id':x,'name':PLAYER_FIELDS.get(x,f'FIELD_{x:02X}')} for x in map_pc],
      'notes':['PC diverges from PS2 OffSeasonStruct after common early tables. PC has 21 RatingProfile records (not 20), 34-byte AttribProfile records with 21 value-mod bytes, then the same 6-byte initial-age and 24-byte AgeProfile concepts.','The final 15 active bytes at 0x894..0x8A2 are retained raw because their exact PC authoring label is not yet proven.','File bytes 0x8A3 onward are overwritten by the constructor field map and are not active as supplied placeholders in this path.']
    }

def decode_plyrevol(b):
    if len(b)!=824: raise ValueError('plyrevol.bin size mismatch')
    fss=[]
    for i in range(8):
      o=0x261+i*11; r=b[o:o+11]
      fss.append({'index':i,'name':FSS_NAMES[i],'bit':FSS_BITS[i],
                  'selectors':list(r[:3]),'selector_names':[SELECTOR.get(x,f'ID_{x}') for x in r[:3]],
                  'minimums':list(r[3:6]),'position_weights_C_PF_SF_SG_PG':list(r[6:11])})
    return {
      'size':len(b),'native_constructor_copy_bytes':848,
      'bucket_thresholds_6_file_0x0be':list(b[0x0BE:0x0C4]),
      'normalized_value_thresholds_5_file_0x0c4':list(b[0x0C4:0x0C9]),
      'age18_22_probability_matrix_5x7_file_0x215':matrix(b,0x215,5,7),
      'four_way_thresholds_file_0x238':list(b[0x238:0x23C]),
      'probability_block_file_0x23c_0x25e':list(b[0x23C:0x25F]),
      'hard_threshold_file_0x25f':b[0x25F],
      'adjacent_value_file_0x260':b[0x260],
      'fss_records_8x11':fss,
      'age_bucket_distribution_region_0x2d7':list(b[0x2D7:0x2F5]),
      'signed_age_modifiers_18_40_by_2yr_bucket_file_0x2f5':[s8(x) for x in b[0x2F5:0x301]],
      'comparison_coefficients_region_0x307_0x311':list(b[0x307:0x311]),
      'notes':['FSS records and scoring are native-confirmed.','0x004F9A10 evolves WORKETHC using age 18..40, an age modifier table, and a 5-way distribution block.','0x004F9AA0 and 0x004F9B00 are probability tests using age/value buckets; exact high-level EA labels remain unresolved.','0x004FA020 compares players using rating differences plus SPEED/WORKETHC/SUPERSTAR with coefficients near 0x30B..0x30E.','Constructor reads beyond supplied file into padded resource data, then overwrites a selector map; decoder does not invent bytes beyond file end.']
    }

def decode_nbastaff(b):
    if len(b)!=1352: raise ValueError('nbastaff.bin size mismatch')
    map1=[0x10,0x11,0x12,0x23,0x13,0x19,0x1E,0x18,0x14,0x15,0x17,0x16,0x1A,0x1C,0x1D,0x1F,0x1B,0x22,0x20,0xFF]
    map2=[0x09,0x0A,0x0B,0x18,0x0C,0x12,0x17,0x11,0x0D,0x0E,0x10,0x0F,0x13,0x15,0x16,0x00,0x14,0x00,0x00]
    # Active scoring regions proven by 0x004F7CC0. File offsets are object offsets - 4.
    regions={
      'category0_bases_file_0x50_0x52':list(b[0x50:0x53]),
      'category0_curves_file_0x53_0x74':list(b[0x53:0x75]),
      'category0_optional_13stride_file_0xbe':list(b[0xBE:0x120]),
      'category1_base_file_0x21d':b[0x21D],
      'category1_curve_file_0x21e':list(b[0x21E:0x25A]),
      'category1_extras_file_0x25a_0x25c':list(b[0x25A:0x25D]),
      'category2_bases_file_0x32d_0x32f':list(b[0x32D:0x330]),
      'category2_curves_file_0x330_0x34d':list(b[0x330:0x34E]),
      'category2_optional_file_0x3f7':list(b[0x3F7:0x460]),
      'three_way_cash_allocation_table_near_file_0x499':list(b[0x499:0x4C0]),
    }
    return {
      'size':len(b),'native_constructor_copy_bytes':1396,
      'active_scoring_regions':regions,
      'constructor_field_map_1_20':[{'id':x,'name':PLAYER_FIELDS.get(x,'SENTINEL' if x==0xFF else f'FIELD_{x:02X}')} for x in map1],
      'constructor_field_map_2_19':[{'id':x,'name':PLAYER_FIELDS.get(x,f'FIELD_{x:02X}')} for x in map2],
      'notes':['0x004F7CC0 has three category branches (0,1,2), each using BIN base coefficients + curves through common interpolation helper 0x004D5650.','Executable exposes STAFFCAT_COACH, STAFFCAT_TRAINER, STAFFCAT_SCOUT, but exact numeric branch-to-label assignment has not been proven, so this decoder keeps category0/1/2 neutral.','0x004F7E90 uses a Rand(10)-selected three-way percentage allocation table near object+0x49D and enforces exact requested total through correction.','Constructor reads 1396 bytes from padded resource buffer although supplied file is 1352 bytes; generated lookup maps live after supplied bytes.']
    }

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('dir',nargs='?',default='bin_decode'); ap.add_argument('-o','--out',default='decoded_bins.json'); args=ap.parse_args()
    root=Path(args.dir)
    decoders={'cashdata.bin':decode_cashdata,'tradeval.bin':decode_tradeval,'primacy.bin':decode_primacy,'lineups.bin':decode_lineups,'offseasn.bin':decode_offseason,'plyrevol.bin':decode_plyrevol,'nbastaff.bin':decode_nbastaff}
    out={}
    for name,fn in decoders.items():
        p=root/name
        if not p.exists(): out[name]={'error':'missing'}; continue
        b=p.read_bytes(); out[name]={'sha256':sha(p),'decoded':fn(b)}
    Path(args.out).write_text(json.dumps(out,indent=2),encoding='utf-8')
    print(f'wrote {args.out}')
if __name__=='__main__': main()
