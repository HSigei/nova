import React from 'react';
import Link from 'next/link';
import { Property } from '@/types';
import { MapPin, Users, Bed, Bath } from 'lucide-react';

interface PropertyCardProps {
  property: Property;
}

export const PropertyCard: React.FC<PropertyCardProps> = ({ property }) => {
  return (
    <div className="bg-white border border-[#EBE5D8] flex flex-col overflow-hidden group shadow-sm hover:shadow-md transition-all duration-300">
      <div className="relative h-80 overflow-hidden bg-neutral-100">
        <img
          src={property.heroImage}
          alt={property.name}
          className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-700"
        />
        <div className="absolute top-4 left-4 bg-neutral-950/90 text-white text-[10px] px-3.5 py-1.5 uppercase tracking-widest font-semibold">
          {property.category}
        </div>
        <div className="absolute bottom-4 right-4 bg-[#FBF9F5]/95 backdrop-blur-sm text-neutral-950 px-3 py-1.5 text-xs font-serif font-medium">
          ${property.pricePerNight.toLocaleString()} USD <span className="text-[10px] font-sans text-neutral-600">/ night</span>
        </div>
      </div>
      <div className="p-8 flex flex-col flex-grow justify-between space-y-6">
        <div>
          <div className="flex items-center text-xs uppercase tracking-widest text-[#8C6D48] font-semibold mb-2">
            <MapPin className="w-3.5 h-3.5 mr-1.5" /> {property.location}
          </div>
          <h3 className="font-serif text-2xl font-light text-neutral-950 mb-3 group-hover:text-[#8C6D48] transition-colors">
            {property.name}
          </h3>
          <p className="text-neutral-600 font-light text-sm line-clamp-2 leading-relaxed mb-6">
            {property.tagline}
          </p>
          <div className="grid grid-cols-3 gap-2 py-4 border-y border-[#F0EBE1] text-xs text-neutral-600 font-medium">
            <div className="flex items-center gap-1.5">
              <Users className="w-4 h-4 text-neutral-500" />
              <span>Up to {property.maxGuests}</span>
            </div>
            <div className="flex items-center gap-1.5">
              <Bed className="w-4 h-4 text-neutral-500" />
              <span>{property.bedrooms} Suites</span>
            </div>
            <div className="flex items-center gap-1.5">
              <Bath className="w-4 h-4 text-neutral-500" />
              <span>{property.bathrooms} Baths</span>
            </div>
          </div>
        </div>
        <div className="pt-2">
          <Link
            href={`/properties/${property.id}`}
            className="w-full text-center block bg-neutral-950 text-white hover:bg-neutral-800 transition-colors py-3.5 px-6 text-[10px] uppercase tracking-[0.25em] font-bold"
          >
            Explore Sanctuary &rarr;
          </Link>
        </div>
      </div>
    </div>
  );
};
