'use client';

import React from 'react';
import { Header } from '@/components/Header';
import { Footer } from '@/components/Footer';
import propertiesData from '@/data/properties.json';
import { Property } from '@/types';

export default function Booking() {
  const properties: Property[] = propertiesData as Property[];
  const [selectedProp, setSelectedProp] = React.useState(properties[0]?.id || '');
  const [submitted, setSubmitted] = React.useState(false);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitted(true);
  };

  return (
    <div className="min-h-screen flex flex-col bg-neutral-50 text-neutral-900">
      <Header />
      <main className="flex-grow">
        <section className="bg-neutral-900 text-white py-16">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
            <h1 className="font-display text-4xl sm:text-5xl font-bold tracking-tight mb-4">
              Reserve Your Stay
            </h1>
            <p className="text-neutral-300 text-lg max-w-2xl mx-auto">
              Select your dates and property to request a reservation.
            </p>
          </div>
        </section>

        <section className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
          {submitted ? (
            <div className="bg-white p-8 rounded-lg shadow-sm border border-neutral-200 text-center">
              <h2 className="font-display text-2xl font-bold text-neutral-900 mb-4">
                Reservation Requested
              </h2>
              <p className="text-neutral-600 mb-6">
                Thank you for your interest in Maison Noir. A reservation specialist will review your details and contact you shortly.
              </p>
              <p className="text-xs text-neutral-400 italic">
                (Note: This is a fictional booking interface. No real transactions are processed.)
              </p>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="bg-white p-8 rounded-lg shadow-sm border border-neutral-200 space-y-6">
              <div>
                <label className="block text-sm font-medium text-neutral-700 mb-2">
                  Select Property
                </label>
                <select
                  value={selectedProp}
                  onChange={(e) => setSelectedProp(e.target.value)}
                  className="w-full border border-neutral-300 rounded-md p-3 focus:outline-none focus:ring-2 focus:ring-accent"
                >
                  {properties.map((p) => (
                    <option key={p.id} value={p.id}>{p.name} - {p.location}</option>
                  ))}
                </select>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-neutral-700 mb-2">Check-In</label>
                  <input type="date" required className="w-full border border-neutral-300 rounded-md p-3 focus:outline-none focus:ring-2 focus:ring-accent" />
                </div>
                <div>
                  <label className="block text-sm font-medium text-neutral-700 mb-2">Check-Out</label>
                  <input type="date" required className="w-full border border-neutral-300 rounded-md p-3 focus:outline-none focus:ring-2 focus:ring-accent" />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-neutral-700 mb-2">Full Name</label>
                  <input type="text" required placeholder="John Doe" className="w-full border border-neutral-300 rounded-md p-3 focus:outline-none focus:ring-2 focus:ring-accent" />
                </div>
                <div>
                  <label className="block text-sm font-medium text-neutral-700 mb-2">Email Address</label>
                  <input type="email" required placeholder="john@example.com" className="w-full border border-neutral-300 rounded-md p-3 focus:outline-none focus:ring-2 focus:ring-accent" />
                </div>
              </div>

              <div>
                <button
                  type="submit"
                  className="w-full bg-primary text-white py-3 rounded-md font-semibold hover:bg-neutral-800 transition-colors"
                >
                  Confirm Reservation Request
                </button>
              </div>
            </form>
          )}
        </section>
      </main>
      <Footer />
    </div>
  );
}
