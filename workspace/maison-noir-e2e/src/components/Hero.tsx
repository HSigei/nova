import React from 'react';
import Link from 'next/link';

export const Hero: React.FC = () => {
  return (
    <section className="relative bg-neutral-950 text-white min-h-[85vh] flex items-center justify-center">
      <div className="absolute inset-0 overflow-hidden">
        <img
          src="https://images.unsplash.com/photo-1542314831-068cd1dbfeeb?auto=format&fit=crop&w=1920&q=80"
          alt="Luxury Resort"
          className="w-full h-full object-cover opacity-45 scale-105"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-neutral-950 via-neutral-950/75 to-neutral-950/60" />
      </div>
      <div className="relative max-w-4xl mx-auto px-6 lg:px-8 py-32 text-center z-10">
        <span className="text-[#E5B25D] uppercase tracking-[0.4em] text-[10px] font-bold mb-6 block">
          Curated Sanctuaries &bull; Private Estates &bull; Slow Living
        </span>
        <h1 className="font-serif text-4xl sm:text-6xl lg:text-7xl font-light tracking-tight mb-8 text-white leading-[1.1]">
          Refined Luxury Hospitality
        </h1>
        <p className="max-w-xl mx-auto text-lg sm:text-xl text-white mb-12 font-light leading-relaxed">
          A collection of rare architectural sanctuaries designed for discerning travelers seeking absolute privacy and uncompromising service.
        </p>
        <div className="flex flex-col sm:flex-row justify-center items-center gap-5">
          <Link
            href="/destinations"
            className="w-full sm:w-auto bg-[#FBF9F5] text-[#121212] px-10 py-4 font-bold text-[10px] tracking-[0.3em] uppercase hover:bg-white transition-all shadow-xl"
          >
            Explore Destinations
          </Link>
          <Link
            href="/booking"
            className="w-full sm:w-auto bg-white text-neutral-950 px-10 py-4 font-bold text-[10px] tracking-[0.3em] uppercase hover:bg-neutral-200 transition-all shadow-xl"
          >
            Reserve Experience
          </Link>
        </div>
      </div>
    </section>
  );
};
