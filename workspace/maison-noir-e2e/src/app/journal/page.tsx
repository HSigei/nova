import React from 'react';
import { Header } from '@/components/Header';
import { Footer } from '@/components/Footer';
import articlesData from '@/data/articles.json';
import { Article } from '@/types';
import { formatDate } from '@/lib/utils';

export default function Journal() {
  const articles: Article[] = articlesData as Article[];

  return (
    <div className="min-h-screen flex flex-col bg-neutral-50 text-neutral-900">
      <Header />
      <main className="flex-grow">
        <section className="bg-neutral-900 text-white py-16">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
            <h1 className="font-display text-4xl sm:text-5xl font-bold tracking-tight mb-4">
              Maison Noir Journal
            </h1>
            <p className="text-neutral-300 text-lg max-w-2xl mx-auto">
              Editorial stories exploring design, architecture, culture, and slow travel.
            </p>
          </div>
        </section>

        <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
            {articles.map((art) => (
              <article key={art.id} className="bg-white rounded-lg overflow-hidden border border-neutral-200 shadow-sm">
                <img
                  src={art.coverImage.startsWith('/') ? 'https://images.unsplash.com/photo-1542314831-068cd1dbfeeb?auto=format&fit=crop&w=800&q=80' : art.coverImage}
                  alt={art.title}
                  className="w-full h-48 object-cover"
                />
                <div className="p-6">
                  <span className="text-xs font-semibold text-accent uppercase tracking-wider block mb-2">
                    {art.category}
                  </span>
                  <h3 className="font-display text-xl font-bold text-neutral-900 mb-2">
                    {art.title}
                  </h3>
                  <p className="text-neutral-600 text-sm mb-4 line-clamp-3">
                    {art.excerpt}
                  </p>
                  <div className="flex items-center justify-between text-xs text-neutral-500 pt-4 border-t border-neutral-100">
                    <span>{art.author.name}</span>
                    <span>{formatDate(art.publishedAt)}</span>
                  </div>
                </div>
              </article>
            ))}
          </div>
        </section>
      </main>
      <Footer />
    </div>
  );
}
