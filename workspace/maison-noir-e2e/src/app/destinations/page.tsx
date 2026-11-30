'use client';

import React from 'react';
import { Header } from '@/components/Header';
import { Footer } from '@/components/Footer';
import { PropertyCard } from '@/components/PropertyCard';
import propertiesData from '@/data/properties.json';
import { Property } from '@/types';

export default function Destinations() {
  const properties: Property[] = propertiesData as Property[];
  const [search, setSearch] = React.useState('');
  const [category, setCategory] = React.useState<string>('All');

  const categories = ['All', 'Boutique Hotel', 'Private Villa', 'Alpine Chalet', 'Coastal Sanctuary', 'Desert Estate'];

  const filtered = properties.filter(p => {
    const matchesSearch = p.name.toLowerCase().includes(search.toLowerCase()) || p.location.toLowerCase().includes(search.toLowerCase());
    const matchesCategory = category === 'All' || p.category === category;
    return matchesSearch && matchesCategory;
  });

  return (
    <div className="min-h-screen flex flex-col bg-neutral-50 text-neutral-900">
      <Header />
      <main className="flex-grow">
        <section className="bg-neutral-900 text-white py-16">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
            <h1 className="font-display text-4xl sm:text-5xl font-bold tracking-tight mb-4">
              Our Destinations
            </h1>
            <p className="text-neutral-300 text-lg max-w-2xl mx-auto">
              Explore our curated collection of exceptional properties across the world's most captivating locations.
            </p>
          </div>
        </section>

        <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
          <div className="flex flex-col sm:flex-row gap-4 mb-8">
            <div className="relative flex-1">
              <input
                type="text"
                placeholder="Search destinations..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="w-full bg-white border border-neutral-300 rounded-lg px-4 py-3 text-neutral-900 placeholder-neutral-500 focus:outline-none focus:border-accent focus:ring-2 focus:ring-accent/20"
              />
            </div>
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="bg-white border border-neutral-300 rounded-lg px-4 py-3 text-neutral-900 focus:outline-none focus:border-accent focus:ring-2 focus:ring-accent/20"
            >
              {categories.map(cat => (
                <option key={cat} value={cat}>{cat}</option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
            {filtered.map((prop) => (
              <PropertyCard key={prop.id} property={prop} />
            ))}
          </div>

          {filtered.length === 0 && (
            <div className="text-center py-12 text-neutral-500">
              No destinations match your criteria.
            </div>
          )}
        </section>
      </main>
      <Footer />
    </div>
  );
}
