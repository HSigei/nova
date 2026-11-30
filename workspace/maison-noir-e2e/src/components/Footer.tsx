'use client';

import React from 'react';
import Link from 'next/link';

export const Footer: React.FC = () => {
  return (
    <footer className="bg-neutral-950 text-white border-t border-neutral-800">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-20">
        <div className="grid grid-cols-1 md:grid-cols-12 gap-12 lg:gap-16">
          <div className="md:col-span-4">
            <h3 className="font-serif text-2xl font-light tracking-tight mb-6 text-white uppercase">
              Maison Noir
            </h3>
            <p className="text-neutral-300 text-sm leading-relaxed font-light max-w-sm">
              Curated boutique luxury properties and unforgettable experiences for the discerning traveler seeking architectural beauty and slow living.
            </p>
          </div>
          <div className="md:col-span-2">
            <h4 className="font-bold mb-6 text-[10px] tracking-[0.3em] uppercase text-white">
              Navigation
            </h4>
            <ul className="space-y-3 text-sm text-neutral-300 font-light">
              <li><Link href="/destinations" className="hover:text-white transition-colors py-1 block">Destinations</Link></li>
              <li><Link href="/experiences" className="hover:text-white transition-colors py-1 block">Experiences</Link></li>
              <li><Link href="/journal" className="hover:text-white transition-colors py-1 block">Journal</Link></li>
              <li><Link href="/philosophy" className="hover:text-white transition-colors py-1 block">Philosophy</Link></li>
              <li><Link href="/booking" className="hover:text-white transition-colors py-1 block">Booking</Link></li>
            </ul>
          </div>
          <div className="md:col-span-2">
            <h4 className="font-bold mb-6 text-[10px] tracking-[0.3em] uppercase text-white">
              Contact
            </h4>
            <ul className="space-y-3 text-sm text-neutral-300 font-light">
              <li>concierge@maisonnoir.com</li>
              <li>+41 22 819 3000</li>
              <li>Geneva, Switzerland</li>
            </ul>
          </div>
          <div className="md:col-span-4">
            <h4 className="font-bold mb-6 text-[10px] tracking-[0.3em] uppercase text-white">
              Journal & Private Access
            </h4>
            <p className="text-neutral-300 text-sm mb-6 font-light">Subscribe for private destination releases and architectural monographs.</p>
            <form onSubmit={(e) => { e.preventDefault(); alert('Thank you for subscribing to Maison Noir private journal.'); }} className="flex flex-row">
              <input
                type="email"
                placeholder="Enter your email"
                className="bg-neutral-900 text-white px-5 py-3.5 rounded-l-sm text-sm border border-neutral-700 focus:outline-none focus:border-amber-400 w-full placeholder:text-neutral-500 transition-colors"
                required
              />
              <button
                type="submit"
                className="bg-white text-neutral-950 px-6 py-3.5 text-[10px] uppercase tracking-[0.25em] font-bold hover:bg-neutral-200 transition-colors rounded-r-sm whitespace-nowrap"
              >
                Join
              </button>
            </form>
          </div>
        </div>
        <div className="mt-16 pt-8 border-t border-neutral-800 flex flex-col sm:flex-row justify-between items-center text-[10px] text-neutral-400 font-light">
          <p>&copy; 2025 Maison Noir Hospitality Group. All rights reserved.</p>
          <div className="flex space-x-6 mt-4 sm:mt-0">
            <span className="hover:text-white cursor-pointer transition-colors">Privacy Policy</span>
            <span className="hover:text-white cursor-pointer transition-colors">Terms of Sanctuary</span>
            <span className="hover:text-white cursor-pointer transition-colors">Legal Citing</span>
          </div>
        </div>
      </div>
    </footer>
  );
};

export default Footer;
