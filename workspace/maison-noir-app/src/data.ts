import type { Destination, Experience, JournalArticle } from './types';

export const DESTINATIONS: Destination[] = [
  {
    id: 'villa-mauresque',
    name: 'Villa Mauresque',
    location: 'St. Tropez',
    country: 'France',
    description: 'Coastal elegance and unparalleled privacy overlooking the azure Mediterranean.',
    longDescription: 'Perched on the dramatic cliffs of the French Riviera, Villa Mauresque is an architectural masterpiece celebrating mid-century modernism infused with Provençal charm. Surrounded by ancient pine groves and secluded private coves, this sanctuary offers absolute privacy paired with bespoke butler service and Michelin-starred culinary journeys.',
    images: [
      'https://images.unsplash.com/photo-1580587771525-78b9dba3b914?auto=format&fit=crop&w=1600&q=80',
      'https://images.unsplash.com/photo-1512917774080-9991f1c4c750?auto=format&fit=crop&w=1600&q=80',
      'https://images.unsplash.com/photo-1613490493576-7fde63acd811?auto=format&fit=crop&w=1600&q=80'
    ],
    category: 'coastal',
    priceFrom: 2800,
    rating: 4.98,
    amenities: ['Private Beach Access', 'Infinity Pool', 'Helipad', 'Dedicated Butler', 'Wine Cellar', 'Spa Pavilion'],
    architecture: 'Brutalist-Provençal fusion by Atelier Noir, featuring raw concrete, local stone, and floor-to-ceiling glass.',
    experiences: ['Private yacht charter to Pampelonne', 'Sunset wine tasting with resident sommelier', 'Private helicopter transfer from Nice']
  },
  {
    id: 'chalet-zermatt',
    name: 'Chalet Zermatt Peak',
    location: 'Zermatt',
    country: 'Switzerland',
    description: 'Alpine majesty with uncompromising luxury at the foot of the Matterhorn.',
    longDescription: 'An architectural icon carved into the Swiss Alps, Chalet Zermatt Peak redefines alpine hospitality. Featuring floor-to-ceiling glass walls framing the majestic Matterhorn, open fire pits, state-of-the-art wellness facilities, and private gourmet dining.',
    images: [
      'https://images.unsplash.com/photo-1502784444187-359ac186c5bb?auto=format&fit=crop&w=1600&q=80',
      'https://images.unsplash.com/photo-1542314831-068cd1dbfeeb?auto=format&fit=crop&w=1600&q=80',
      'https://images.unsplash.com/photo-1510798831971-661eb04b3739?auto=format&fit=crop&w=1600&q=80'
    ],
    category: 'alpine',
    priceFrom: 3500,
    rating: 5.0,
    amenities: ['Ski-in / Ski-out', 'Indoor/Outdoor Jacuzzi', 'Private Chef', 'Bio Sauna & Gym', 'Cigar Lounge', 'Chauffeur Service'],
    architecture: 'Contemporary alpine chalet integrating aged timber, zinc roofing, and panoramic structural glass.',
    experiences: ['Heliskiing with elite alpine guides', 'Private fondue evening in an igloo', 'Stargazing with professional astronomer']
  },
  {
    id: 'aman-kyoto',
    name: 'Ryokan Sanso',
    location: 'Kyoto',
    country: 'Japan',
    description: 'A meditative woodland retreat steeped in centuries of Zen philosophy.',
    longDescription: 'Tucked away in a secret valley in northern Kyoto, Ryokan Sanso is surrounded by tranquil moss gardens and towering cryptomeria trees. Designed with traditional tatami mats, cedar woodwork, and private natural hot spring (onsen) baths.',
    images: [
      'https://images.unsplash.com/photo-1493976040374-85c8e12f0c0e?auto=format&fit=crop&w=1600&q=80',
      'https://images.unsplash.com/photo-1503899036084-c55cdd92da26?auto=format&fit=crop&w=1600&q=80',
      'https://images.unsplash.com/photo-1528164344705-475426879c0d?auto=format&fit=crop&w=1600&q=80'
    ],
    category: 'zen',
    priceFrom: 2400,
    rating: 4.96,
    amenities: ['Natural Onsen Baths', 'Tea Ceremony House', 'Zen Meditation Garden', 'Kaiseki Dining', 'Private Yukata Wardrobe'],
    architecture: 'Traditional Sukiya-zukuri architecture honoring meticulous woodwork and seamless indoor-outdoor living.',
    experiences: ['Private tea ceremony with grandmaster', 'Exclusive dawn access to Ryoan-ji temple', 'Bonsai masterclass in private courtyard']
  },
  {
    id: 'palazzo-venetian',
    name: 'Palazzo Contarini',
    location: 'Venice',
    country: 'Italy',
    description: 'Palatial Gothic grandeur opening directly onto the tranquil Venetian canals.',
    longDescription: 'A 16th-century noble palazzo meticulously restored by contemporary Italian designers. Original frescoed ceilings and Murano chandeliers meet minimalist Italian furnishings, private water entrance, and secluded rooftop altana.',
    images: [
      'https://images.unsplash.com/photo-1514896856005-9728637c688d?auto=format&fit=crop&w=1600&q=80',
      'https://images.unsplash.com/photo-1523906834658-6e24ef2386f9?auto=format&fit=crop&w=1600&q=80',
      'https://images.unsplash.com/photo-1534447677768-be436bb09401?auto=format&fit=crop&w=1600&q=80'
    ],
    category: 'historic',
    priceFrom: 3100,
    rating: 4.95,
    amenities: ['Private Water Taxi Dock', 'Rooftop Altana', 'Original Frescoes', 'Personal Butler', 'Contemporanea Art Collection'],
    architecture: 'Venetian Gothic palazzo featuring Istrian stone, Gothic triforora windows, and restored terrazzo floors.',
    experiences: ['Private after-hours tour of Doge’s Palace', 'Glassblowing workshop on Murano', 'Private gondola serenade at midnight']
  },
  {
    id: 'desert-namibia',
    name: 'Sossusvlei Dunes Sanctuary',
    location: 'Namib Desert',
    country: 'Namibia',
    description: 'Minimalist glass pavilions floating amidst the world’s most ancient red sands.',
    longDescription: 'Where the desert meets the endless African sky, this sanctuary offers profound silence and untamed beauty. Designed with solar glass, sustainable natural materials, and private plunge pools overlooking the majestic dunes.',
    images: [
      'https://images.unsplash.com/photo-1509316975850-ff9c5deb0cd9?auto=format&fit=crop&w=1600&q=80',
      'https://images.unsplash.com/photo-1516026672322-bc52d61a55d5?auto=format&fit=crop&w=1600&q=80',
      'https://images.unsplash.com/photo-1489493183565-60655d8f2249?auto=format&fit=crop&w=1600&q=80'
    ],
    category: 'desert',
    priceFrom: 2200,
    rating: 4.97,
    amenities: ['Private Plunge Pools', 'Stargazing Roof Deck', 'Guided Desert Safaris', 'Solar Powered Sanctuary', 'Outdoors Fire Pit'],
    architecture: 'Eco-conscious pavilions crafted from rammed earth, weathering steel, and anti-reflective glass.',
    experiences: ['Hot air balloon safari over Deadvlei at sunrise', 'Expert-led desert fauna tracking', 'Private candlelit dinner in the dunes']
  },
  {
    id: 'domaine-murtoli',
    name: 'Domaine de Murtoli',
    location: 'Corsica',
    country: 'France',
    description: 'Restored ancient shepherd stone houses scattered across a wild coastal valley.',
    longDescription: 'Spanning 2,500 hectares of pristine nature valleys, riverbeds, and unblemished coastline, Murtoli is an invitation to authentic rustic luxury. Private stone sheepfolds equipped with modern comforts, private golf course, and farm-to-table dining.',
    images: [
      'https://images.unsplash.com/photo-1533105079780-92b9be482077?auto=format&fit=crop&w=1600&q=80',
      'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1600&q=80',
      'https://images.unsplash.com/photo-1470071459604-3b5ec3a7fe05?auto=format&fit=crop&w=1600&q=80'
    ],
    category: 'coastal',
    priceFrom: 2600,
    rating: 4.94,
    amenities: ['Private Beach Restaurant', 'Golf Course in Nature', 'Organic Farm', 'Horseback Riding', 'Thermal Springs'],
    architecture: '17th-century Corsican stone pastoral architecture restored with understated interior luxury.',
    experiences: ['Private fishing in the Tavignanu river', 'Truffle and herb foraging with local botanist', 'Sunset horseback ride along the shore']
  }
];

export const EXPERIENCES: Experience[] = [
  {
    id: 'private-dining',
    title: 'Gastronomy & Rare Vintages',
    description: 'Private culinary journeys curated by Michelin-starred chefs in secluded architectural settings.',
    longDescription: 'Our culinary philosophy honors terroir, season, and provenance. Enjoy custom tasting menus paired with rare private-cellar vintages served in cliffside caves, ancient olive groves, or private glass conservatories.',
    image: 'https://images.unsplash.com/photo-1550966871-3ed3cdb5ed0c?auto=format&fit=crop&w=1200&q=80',
    category: 'dining',
    duration: '4 Hours',
    priceFrom: 850,
    location: 'All Destinations'
  },
  {
    id: 'wellness-retreat',
    title: 'Sanctuary of Restoration',
    description: 'Holistic wellness rituals combining ancient healing traditions with modern bio-hacking.',
    longDescription: 'Restore equilibrium through customized wellness programs including private yoga sessions at dawn, sound bath therapy, cryotherapy, and bespoke herbal body treatments using organic indigenous botanicals.',
    image: 'https://images.unsplash.com/photo-1540555700478-4be289fbecef?auto=format&fit=crop&w=1200&q=80',
    category: 'wellness',
    duration: 'Full Day',
    priceFrom: 1200,
    location: 'Kyoto & Zermatt'
  },
  {
    id: 'architecture-tour',
    title: 'Architectural Heritage Masters',
    description: 'Private behind-the-scenes access to iconic modernist and historical buildings with renowned architectural historians.',
    longDescription: 'Explore the dialogue between structure and landscape. Enjoy exclusive entry to private residential masterpieces, modernist foundations, and UNESCO heritage sites not open to the general public.',
    image: 'https://images.unsplash.com/photo-1600585154340-be6161a56a0c?auto=format&fit=crop&w=1200&q=80',
    category: 'architecture',
    duration: 'Full Day',
    priceFrom: 1500,
    location: 'Venice & St. Tropez'
  },
  {
    id: 'private-excursion',
    title: 'Uncharted Wilderness Excursions',
    description: 'Tailored expeditions into untouched natural reserves with expert naturalists and private transport.',
    longDescription: 'From secret alpine glacier crossings to secluded desert waterholes and private yacht excursions in untouched coves, discover the world away from crowds with consummate safety and discretion.',
    image: 'https://images.unsplash.com/photo-1469854523086-cc02fe5d8800?auto=format&fit=crop&w=1200&q=80',
    category: 'adventure',
    duration: 'Multi-Day Available',
    priceFrom: 2000,
    location: 'Namibia & Corsica'
  }
];

export const JOURNAL_ARTICLES: JournalArticle[] = [
  {
    id: 'architecture-of-silence',
    title: 'The Architecture of Silence: Why Modern Luxury Demands Emptiness',
    excerpt: 'In an age of hyper-connectivity, absolute quiet and generous negative space have become the ultimate luxury commodities.',
    content: 'True luxury is no longer about accumulation; it is about subtraction. When we strip away visual noise, superfluous ornamentation, and digital intrusion, what remains is the profound resonance of space, light, and silence. At Maison Noir, our sanctuaries are designed around the concept of negative space—allowing raw concrete, aged timber, and shifting natural light to compose an atmosphere of supreme calm.',
    image: 'https://images.unsplash.com/photo-1600596542815-ffad4c1539a9?auto=format&fit=crop&w=1600&q=80',
    category: 'Design Philosophy',
    author: 'Elena Vance, Creative Director',
    date: 'November 18, 2026',
    readTime: '6 min read'
  },
  {
    id: 'slow-living-corsica',
    title: 'Slow Living in the Maquis: A Journey Through Untamed Corsica',
    excerpt: 'Far from the hurried tourist routes, Domaine de Murtoli offers a masterclass in unhurried, land-connected existence.',
    content: 'The scent of wild myrtle and salt hangs heavy in the Corsican breeze. Here, time is measured not by clocks, but by the arc of the sun and the ebb and flow of the tide. In our stone sheepfolds, mornings begin with warm bread from local village bakers and end with starlit dinners cooked over open olive-wood embers.',
    image: 'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1600&q=80',
    category: 'Destination',
    author: 'Marc Laurent',
    date: 'November 12, 2026',
    readTime: '8 min read'
  },
  {
    id: 'zen-craft-kyoto',
    title: 'The Unseen Hand: Preserving Wooden Joinery in Kyoto',
    excerpt: 'Inside the centuries-old woodworking traditions that give Japanese sanctuaries their timeless structural integrity.',
    content: 'Without a single nail or screw, traditional Japanese joinery (Kigumi) locks timber frames together with earthquake-defying flexibility. We explore the master craftsmen who spend decades perfecting the chisel, keeping a silent tradition alive in an automated world.',
    image: 'https://images.unsplash.com/photo-1503899036084-c55cdd92da26?auto=format&fit=crop&w=1600&q=80',
    category: 'Craftsmanship',
    author: 'Kenji Sato',
    date: 'October 29, 2026',
    readTime: '5 min read'
  }
];
