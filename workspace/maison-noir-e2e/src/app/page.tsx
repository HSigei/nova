import Header from '@/components/Header';
import { Hero } from '@/components/Hero';
import { PropertyCard } from '@/components/PropertyCard';
import Footer from '@/components/Footer';
import { properties, articles } from '@/data';
import Link from 'next/link';

export default function Home() {
  const featuredProperties = properties.slice(0, 3);

  return (
    <div className="min-h-screen flex flex-col bg-[#F9F7F2] text-neutral-900 font-sans antialiased">
      <Header />
      <main className="flex-grow">
        <Hero />

        {/* Featured Destinations */}
        <section className="py-28 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto">
          <div className="flex flex-col md:flex-row md:items-end justify-between mb-16 gap-6 pb-6 border-b border-[#EAE3D2]">
            <div>
              <span className="text-[#8C6D48] uppercase tracking-[0.3em] text-[10px] font-bold mb-3 block">
                Portfolio Showcase
              </span>
              <h2 className="font-serif text-3xl sm:text-5xl font-light text-neutral-950">
                Curated Destinations
              </h2>
            </div>
            <Link
              href="/destinations"
              className="text-[10px] tracking-[0.25em] uppercase font-bold text-neutral-950 hover:text-[#8C6D48] transition-colors inline-flex items-center gap-2 py-2"
            >
              View All Properties &rarr;
            </Link>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {featuredProperties.map((property) => (
              <PropertyCard key={property.id} property={property} />
            ))}
          </div>
        </section>

        {/* Philosophy Section */}
        <section className="bg-neutral-950 text-neutral-100 py-36 px-4 sm:px-6 lg:px-8 relative overflow-hidden">
          <div className="max-w-4xl mx-auto text-center relative z-10">
            <span className="text-[#E5B25D] uppercase tracking-[0.3em] text-[10px] font-bold mb-6 block">
              The Maison Noir Philosophy
            </span>
            <h2 className="font-serif text-3xl sm:text-5xl lg:text-6xl font-normal leading-tight mb-10 text-white tracking-tight">
              &ldquo;Luxury is not an excess. It is the absolute freedom of time, space, and silence.&rdquo;
            </h2>
            <p className="text-neutral-300 text-base sm:text-lg font-light leading-relaxed max-w-2xl mx-auto mb-12">
              Every sanctuary in our portfolio is meticulously chosen for its architectural integrity, profound connection to nature, and uncompromising commitment to guest privacy.
            </p>
            <Link
              href="/philosophy"
              className="inline-block bg-[#FBF9F5] text-neutral-950 px-9 py-4 rounded-sm text-[10px] uppercase tracking-[0.25em] font-bold hover:bg-white transition-colors shadow-lg"
            >
              Discover Our Philosophy
            </Link>
          </div>
        </section>

        {/* Journal Previews */}
        <section className="py-28 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto">
          <div className="text-center max-w-2xl mx-auto mb-20">
            <span className="text-[#8C6D48] uppercase tracking-[0.3em] text-[10px] font-bold mb-3 block">
              Editorial Journal
            </span>
            <h2 className="font-serif text-3xl sm:text-4xl font-light text-neutral-950">
              Stories on Architecture & Slow Living
            </h2>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-12">
            {articles.slice(0, 2).map((article) => (
              <article key={article.id} className="group cursor-pointer bg-white p-6 border border-[#EBE5D8] shadow-sm hover:shadow-md transition-all">
                <div className="relative h-80 overflow-hidden mb-6 bg-neutral-100">
                  <img
                    src={article.coverImage}
                    alt={article.title}
                    className="w-full h-full object-cover transition-transform duration-700 group-hover:scale-105"
                  />
                  <div className="absolute top-4 left-4 bg-neutral-950/90 text-white text-[10px] px-3.5 py-1.5 uppercase tracking-widest font-semibold">
                    {article.category}
                  </div>
                </div>
                <div className="text-[11px] text-neutral-500 uppercase tracking-widest mb-2 font-semibold">
                  {article.readTime} &bull; {article.publishedAt}
                </div>
                <h3 className="font-serif text-2xl font-light text-neutral-950 mb-3 group-hover:text-[#8C6D48] transition-colors">
                  {article.title}
                </h3>
                <p className="text-neutral-700 font-light text-sm leading-relaxed">
                  {article.excerpt}
                </p>
              </article>
            ))}
          </div>
        </section>
      </main>
      <Footer />
    </div>
  );
}
