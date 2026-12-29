import type { ShopCategory, ShopItemDef } from './types';

export interface ShopCategoryMeta {
  id: ShopCategory;
  label: string;
  suggested?: boolean;
}

export const SHOP_CATEGORIES: ShopCategoryMeta[] = [
  { id: 'katil', label: 'Katil' },
  { id: 'hiasan', label: 'Hiasan' },
  { id: 'bilik_air', label: 'Bilik air' },
  { id: 'perabot', label: 'Perabot' },
  { id: 'pencahayaan', label: 'Pencahayaan' },
  { id: 'pembaikan', label: 'Pembaikan' },
  { id: 'pendingin', label: 'Pendingin' },
  // Tab tambahan lanjutan [cadangan]
  { id: 'elektrik', label: 'Elektrik', suggested: true },
  { id: 'dapur', label: 'Dapur', suggested: true },
  { id: 'teknologi', label: 'Teknologi', suggested: true },
  { id: 'pembersihan', label: 'Pembersihan', suggested: true },
  { id: 'keselamatan', label: 'Keselamatan', suggested: true },
];

export const SHOP_ITEMS: ShopItemDef[] = [
  // Katil
  {
    id: 'katil_bunk',
    name: 'Katil Dua Tingkat',
    category: 'katil',
    kind: 'bed_bunk',
    price: 290,
    qualityPoints: 28,
    boxSize: 'large',
    bedCapacity: 2,
    bedSizeLabel: 'Dua Tingkat',
    description: 'Muat 2 tetamu, jimat ruang bilik.',
  },
  {
    id: 'katil_single',
    name: 'Katil Bujang',
    category: 'katil',
    kind: 'bed_single',
    price: 180,
    qualityPoints: 18,
    boxSize: 'large',
    bedCapacity: 1,
    bedSizeLabel: 'Bujang',
    description: 'Muat 1 tetamu. Sesuai untuk bilik asas.',
  },

  // Hiasan
  {
    id: 'lukisan_dinding',
    name: 'Gambar Hiasan Dinding',
    category: 'hiasan',
    kind: 'painting',
    price: 55,
    qualityPoints: 10,
    boxSize: 'small',
    description: 'Menambah seri suasana bilik.',
  },
  {
    id: 'karpet_lantai',
    name: 'Karpet Bilik',
    category: 'hiasan',
    kind: 'rug',
    price: 65,
    qualityPoints: 11,
    boxSize: 'medium',
    description: 'Lantai lebih selesa dipijak.',
  },

  // Bilik air
  {
    id: 'tandas_baru',
    name: 'Mangkuk Tandas',
    category: 'bilik_air',
    kind: 'toilet',
    price: 140,
    qualityPoints: 14,
    boxSize: 'medium',
    description: 'Wajib ada untuk bilik kosong.',
  },
  {
    id: 'cermin_bilik_air',
    name: 'Cermin Dinding',
    category: 'bilik_air',
    kind: 'mirror',
    price: 65,
    qualityPoints: 9,
    boxSize: 'small',
    description: 'Pasang di bilik air atau ruang bilik.',
  },

  // Perabot
  {
    id: 'meja_tulis',
    name: 'Meja Bilik',
    category: 'perabot',
    kind: 'desk',
    price: 95,
    qualityPoints: 15,
    boxSize: 'medium',
    description: 'Meja penting untuk sistem point & bilik khas.',
  },
  {
    id: 'kerusi_kayu',
    name: 'Kerusi',
    category: 'perabot',
    kind: 'chair',
    price: 45,
    qualityPoints: 8,
    boxSize: 'small',
    description: 'Pasangan terbaik dengan meja.',
  },
  {
    id: 'almari_baju',
    name: 'Almari Pakaian',
    category: 'perabot',
    kind: 'wardrobe',
    price: 165,
    qualityPoints: 17,
    boxSize: 'large',
    description: 'Ruang simpan pakaian tetamu.',
  },
  {
    id: 'rak_kayu',
    name: 'Rak Barang',
    category: 'perabot',
    kind: 'shelf',
    price: 75,
    qualityPoints: 10,
    boxSize: 'medium',
    description: 'Kemaskan ruang bilik atau stor.',
  },

  // Tekstil

  // Pencahayaan
  {
    id: 'mentol_led',
    name: 'Mentol Lampu LED',
    category: 'pencahayaan',
    kind: 'lightbulb',
    price: 20,
    qualityPoints: 8,
    boxSize: 'small',
    isConsumable: true,
    description: 'Pasang pada lampu siling rosak atau kosong.',
  },
  {
    id: 'lampu_siling',
    name: 'Lampu Siling Baharu',
    category: 'pencahayaan',
    kind: 'ceiling_light',
    price: 60,
    qualityPoints: 12,
    boxSize: 'small',
    isConsumable: true,
    description: 'Ganti lampu siling rosak terus berfungsi.',
  },

  // Pembaikan
  {
    id: 'cat_putih_sage',
    name: 'Cat Dinding Hijau Lembut',
    category: 'pembaikan',
    kind: 'wall_paint',
    price: 55,
    qualityPoints: 12,
    boxSize: 'small',
    paintColor: '#dce8df',
    isConsumable: true,
    description: 'Cat semula dinding bilik yang pudar/kotor.',
  },
  {
    id: 'cat_krim',
    name: 'Cat Dinding Krim Hangat',
    category: 'pembaikan',
    kind: 'wall_paint',
    price: 55,
    qualityPoints: 12,
    boxSize: 'small',
    paintColor: '#ede6d8',
    isConsumable: true,
    description: 'Suasana bilik hangat dan mewah.',
  },
  {
    id: 'cat_biru',
    name: 'Cat Dinding Biru Tenang',
    category: 'pembaikan',
    kind: 'wall_paint',
    price: 55,
    qualityPoints: 12,
    boxSize: 'small',
    paintColor: '#d9e5ed',
    isConsumable: true,
    description: 'Warna segar untuk bilik rehat.',
  },

  // Pendingin
  {
    id: 'aircond_unit',
    name: 'Aircond Inverter 1.0HP',
    category: 'pendingin',
    kind: 'aircond',
    price: 220,
    qualityPoints: 26,
    boxSize: 'medium',
    isConsumable: true,
    description: 'Ganti unit aircond rosak di bilik 2-6.',
  },

  // Elektrik [cadangan]
  {
    id: 'kipas_berdiri',
    name: 'Kipas Berdiri',
    category: 'elektrik',
    kind: 'fan',
    price: 85,
    qualityPoints: 10,
    boxSize: 'medium',
    suggested: true,
    description: 'Pengudaraan tambahan untuk bilik.',
  },

  // Dapur [cadangan]
  {
    id: 'peti_sejuk_mini',
    name: 'Peti Sejuk Mini',
    category: 'dapur',
    kind: 'fridge',
    price: 190,
    qualityPoints: 18,
    boxSize: 'medium',
    suggested: true,
    description: 'Kemudahan minuman sejuk tetamu.',
  },
  {
    id: 'cerek_elektrik',
    name: 'Cerek Elektrik',
    category: 'dapur',
    kind: 'kettle',
    price: 45,
    qualityPoints: 7,
    boxSize: 'small',
    suggested: true,
    description: 'Untuk air panas kopi atau teh.',
  },
  {
    id: 'mikro_ketuhar',
    name: 'Mikro Ketuhar',
    category: 'dapur',
    kind: 'microwave',
    price: 150,
    qualityPoints: 14,
    boxSize: 'medium',
    suggested: true,
    description: 'Panaskan makanan dengan mudah.',
  },

  // Teknologi [cadangan]
  {
    id: 'tv_led',
    name: 'TV Pintar 40"',
    category: 'teknologi',
    kind: 'tv',
    price: 260,
    qualityPoints: 22,
    boxSize: 'medium',
    suggested: true,
    description: 'Hiburan utama untuk tetamu.',
  },
  {
    id: 'laptop_kerja',
    name: 'Laptop Kerja',
    category: 'teknologi',
    kind: 'laptop',
    price: 290,
    qualityPoints: 24,
    boxSize: 'small',
    suggested: true,
    description: 'Sesuai untuk bilik kerja khas.',
  },
  {
    id: 'router_wifi',
    name: 'Router WiFi',
    category: 'teknologi',
    kind: 'router',
    price: 75,
    qualityPoints: 12,
    boxSize: 'small',
    suggested: true,
    description: 'Sambungan internet pantas.',
  },

  // Pembersihan [cadangan]
  {
    id: 'set_mop_penyapu',
    name: 'Set Penyapu & Mop',
    category: 'pembersihan',
    kind: 'broom_mop',
    price: 35,
    qualityPoints: 4,
    boxSize: 'small',
    suggested: true,
    description: 'Kelengkapan kemas stor hotel.',
  },

  // Keselamatan [cadangan]
  {
    id: 'penggera_asap',
    name: 'Penggera Asap',
    category: 'keselamatan',
    kind: 'smoke_alarm',
    price: 45,
    qualityPoints: 8,
    boxSize: 'small',
    suggested: true,
    description: 'Keselamatan asas bilik hotel.',
  },
  {
    id: 'peti_selamat',
    name: 'Peti Selamat Mini',
    category: 'keselamatan',
    kind: 'safe_box',
    price: 120,
    qualityPoints: 13,
    boxSize: 'small',
    suggested: true,
    description: 'Simpan barangan berharga tetamu.',
  },
];

export function getShopItem(id: string): ShopItemDef | undefined {
  return SHOP_ITEMS.find((i) => i.id === id);
}

export const PAINT_NAME_MAP: Record<string, string> = {
  '#dce8df': 'Hijau Lembut',
  '#ede6d8': 'Krim Hangat',
  '#d9e5ed': 'Biru Tenang',
  '#bfc0b8': 'Pudar / Kotor',
  '#b6b1a8': 'Plaster Kosong',
};

export function getPaintName(hex: string): string {
  return PAINT_NAME_MAP[hex] ?? 'Warna Tersuai';
}
