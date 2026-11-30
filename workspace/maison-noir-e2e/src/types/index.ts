export type DestinationCategory = 'Europe' | 'Asia & Pacific' | 'Americas' | 'Africa & Middle East';

export type PropertyCategory = 'Boutique Hotel' | 'Private Villa' | 'Alpine Chalet' | 'Coastal Sanctuary' | 'Desert Estate';

export interface Property {
  id: string;
  name: string;
  tagline: string;
  location: string;
  region: DestinationCategory;
  category: PropertyCategory;
  pricePerNight: number;
  rating: number;
  reviewsCount: number;
  heroImage: string;
  gallery: string[];
  description: string;
  longDescription: string;
  architecturalStyle: string;
  architect: string;
  yearBuilt: string;
  maxGuests: number;
  bedrooms: number;
  bathrooms: number;
  sqm: number;
  amenities: {
    iconName: string;
    title: string;
    description: string;
  }[];
  experiences: {
    title: string;
    description: string;
    image: string;
  }[];
  featured: boolean;
}

export interface Experience {
  id: string;
  title: string;
  subtitle: string;
  category: 'Private Dining' | 'Wellness' | 'Culture' | 'Adventure' | 'Architecture' | 'Excursions';
  location: string;
  duration: string;
  groupSize: string;
  image: string;
  gallery: string[];
  description: string;
  highlights: string[];
  pricePerPerson: number;
  featured: boolean;
}

export interface Article {
  id: string;
  title: string;
  excerpt: string;
  content: string[];
  category: 'Architecture' | 'Culinary' | 'Travel' | 'Design' | 'Slow Living';
  author: {
    name: string;
    role: string;
    avatar: string;
  };
  publishedAt: string;
  readTime: string;
  coverImage: string;
  gallery?: string[];
  featured: boolean;
}

export interface BookingState {
  destinationId: string;
  propertyId: string;
  checkIn: string;
  checkOut: string;
  guests: {
    adults: number;
    children: number;
  };
  roomType: string;
  specialRequests: string;
  guestName: string;
  guestEmail: string;
  guestPhone: string;
}
