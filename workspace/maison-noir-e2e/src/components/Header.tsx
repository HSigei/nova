'use client';

import React from 'react';
import Link from 'next/link';
import { Menu, X } from 'lucide-react';

export const Header: React.FC = () => {
  const [isOpen, setIsOpen] = React.useState(false);

  return (
    <header className="bg-[#FAF7F2] sticky top-0 z-50 border-b border-[#E2DCB] shadow-sm">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between items-center h-20">
          <Link href="/" className="font-serif text-2xl font-bold tracking-[0.2em] text-[#000000] uppercase">
            Maison Noir
          </Link>
          <nav className="hidden md:flex items-center space-x-10">
            <Link href="/destinations" className="text-[#000000] hover:text-[#52250A] text-xs uppercase tracking-[0.2em] font-semibold transition-colors">
              Destinations
            </Link>
            <Link href="/experiences" className="text-[#000000] hover:text-[#52250A] text-xs uppercase tracking-[0.2em] font-semibold transition-colors">
              Experiences
            </Link>
            <Link href="/journal" className="text-[#000000] hover:text-[#52250A] text-xs uppercase tracking-[0.2em] font-semibold transition-colors">
              Journal
            </Link>
            <Link href="/philosophy" className="text-[#000000] hover:text-[#52250A] text-xs uppercase tracking-[0.2em] font-semibold transition-colors">
              Philosophy
            </Link>
            <Link href="/booking" className="bg-[#000000] text-[#FFFFFF] px-6 py-3 text-xs uppercase tracking-[0.2em] font-semibold hover:bg-[#222222] transition-colors shadow-sm">
              Reserve
            </Link>
          </nav>
          <button
            onClick={() => setIsOpen(!isOpen)}
            aria-label="Toggle Navigation"
            className="md:hidden text-[#000000]"
          >
            {isOpen ? <X size={24} /> : <Menu size={24} />}
          </button>
        </div>
      </div>
      {isOpen && (
        <div className="md:hidden bg-[#FAF7F2] border-t border-[#E2DCB] px-6 py-6 space-y-4">
          <Link href="/destinations" className="block text-[#000000] text-sm uppercase tracking-widest font-semibold py-2">
            Destinations
          </Link>
          <Link href="/experiences" className="block text-[#000000] text-sm uppercase tracking-widest font-semibold py-2">
            Experiences
          </Link>
          <Link href="/journal" className="block text-[#000000] text-sm uppercase tracking-widest font-medium py-2">
            Journal
          </Link>
          <Link href="/philosophy" className="block text-[#000000] text-sm uppercase tracking-widest font-semibold py-2">
            Philosophy
          </Link>
          <Link href="/booking" className="block text-center bg-[#000000] text-[#FFFFFF] text-xs uppercase tracking-widest font-semibold py-3 mt-4">
            Reserve
          </Link>
        </div>
      )}
    </header>
  );
};

export default Header;
