export interface Destination {
  id: string;
  name: string;
  location: string;
  country: string;
  description: string;
  longDescription: string;
  images: string[];
  category: 'coastal' | 'alpine' | 'zen' | 'desert' | 'historic';
  priceFrom: number;
  rating: number;
  amenities: string[];
  architecture: string;
  experiences: string[];
}

export interface Experience {
  id: string;
  title: string;
  description: string;
  longDescription: string;
  image: string;
  category: 'dining' | 'wellness' | 'cultural' | 'adventure' | 'architecture' | 'excursion';
  duration: string;
  priceFrom: number;
  location: string;
}

export interface JournalArticle {
  id: string;
  title: string;
  excerpt: string;
  content: string;
  image: string;
  category: string;
  author: string;
  date: string;
  readTime: string;
}

export interface Property {
  id: string;
  name: string;
  location: string;
  country: string;
  description: string;
  longDescription: string;
  images: string[];
  architecture: string;
  designDetails: string;
  amenities: string[];
  experiences: string[];
  rooms: Room[];
  locationInfo: string;
}

export interface Room {
  id: string;
  name: string;
  description: string;
  pricePerNight: number;
  capacity: number;
  amenities: string[];
  images: string[];
}
