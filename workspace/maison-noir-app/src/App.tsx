import './index.css';
import { Menu, Search, ArrowRight, MapPin } from 'lucide-react';
import { DESTINATIONS } from './data';

export default function App() {
  return (
    <div className="min-h-screen bg-[#F8F6F0] text-[#1A1A1A] font-sans antialiased">
      {/* Top Announcement Bar */}
      <div className="bg-[#1A1A1A] text-[#F8F6F0] text-[11px] tracking-[0.25em] py-3 text-center uppercase font-light">
        Private Aviation & Bespoke Itineraries Available Upon Request
      </div>

      {/* Navigation */}
      <nav className="sticky top-0 z-50 bg-[#F8F6F0]/90 backdrop-blur-md border-b border-[#E5E4E7]">
        <div className="max-w-7xl mx-auto px-8 lg:px-16 flex items-center justify-between h-24">
          <div className="text-2xl lg:text-3xl font-serif tracking-[0.25em] uppercase font-light">
            Maison Noir
          </div>
          <div className="hidden lg:flex items-center space-x-12 text-xs uppercase tracking-[0.25em] font-medium">
            <a href="#destinations" className="hover:text-[#C5A880] transition-colors">Destinations</a>
            <a href="#experiences" className="hover:text-[#C5A880] transition-colors">Experiences</a>
            <a href="#journal" className="hover:text-[#C5A880] transition-colors">Journal</a>
            <a href="#philosophy" className="hover:text-[#C5A880] transition-colors">Philosophy</a>
          </div>
          <div className="flex items-center space-x-6">
            <button aria-label="Search" className="p-2 hover:opacity-75 transition-opacity">
              <Search size={20} />
            </button>
            <button className="bg-[#1A1A1A] text-[#F8F6F0] px-7 py-3 text-xs uppercase tracking-[0.2em] hover:bg-[#333] transition-colors font-medium">
              Reserve
            </button>
            <button aria-label="Menu" className="p-2 lg:hidden hover:opacity-75 transition-opacity">
              <Menu size={24} />
            </button>
          </div>
        </div>
      </nav>

      {/* Cinematic Hero */}
      <header className="relative h-[85vh] flex flex-col items-center justify-center text-center px-6 overflow-hidden">
        <div className="absolute inset-0 bg-cover bg-center scale-105 transition-transform duration-1000" style={{ backgroundImage: 'url(https://images.unsplash.com/photo-1506744038136-46273834b3fb?auto=format&fit=crop&w=2400&q=80)' }}></div>
        <div className="absolute inset-0 bg-black/40"></div>
        <div className="relative text-white z-10 max-w-4xl mx-auto mt-12">
          <p className="text-xs uppercase tracking-[0.3em] mb-6 text-[#E5E4E7] font-light">Sanctuary &bull; Architecture &bull; Privacy</p>
          <h1 className="text-5xl md:text-7xl lg:text-8xl font-serif font-light mb-8 tracking-tight leading-[1.1]">
            Sanctuary of Silence
          </h1>
          <p className="text-sm md:text-base font-light tracking-[0.15em] uppercase mb-12 max-w-xl mx-auto text-[#E5E4E7]">
            Curated luxury destinations for the world's most discerning travelers.
          </p>
          <a href="#destinations" className="inline-block border border-white/80 text-white px-10 py-4 text-xs uppercase tracking-[0.25em] hover:bg-white hover:text-black transition-all">
            Explore Collection
          </a>
        </div>
      </header>

      {/* Featured Destinations */}
      <section id="destinations" className="py-32 px-6 lg:px-16 max-w-7xl mx-auto">
        <div className="flex flex-col md:flex-row md:items-end justify-between mb-20">
          <div>
            <p className="text-xs uppercase tracking-[0.25em] text-[#666] mb-3">Portfolio</p>
            <h2 className="text-4xl md:text-6xl font-serif font-light">Featured Destinations</h2>
          </div>
          <a href="#all" className="mt-6 md:mt-0 text-xs uppercase tracking-[0.25em] flex items-center gap-3 hover:text-[#C5A880] transition-colors">
            View All Sanctuaries <ArrowRight size={16} />
          </a>
        </div>

        <div className="grid md:grid-cols-3 gap-12 lg:gap-16">
          {DESTINATIONS.slice(0, 3).map((dest) => (
            <div key={dest.id} className="group cursor-pointer flex flex-col">
              <div className="relative overflow-hidden mb-6 h-[520px] w-full bg-[#E5E4E7]">
                <img src={dest.images[0]} alt={dest.name} className="w-full h-full object-cover transition-transform duration-700 group-hover:scale-105" />
                <div className="absolute top-6 left-6 bg-white/95 backdrop-blur-sm px-5 py-2 text-[10px] uppercase tracking-[0.2em] font-medium">
                  {dest.country}
                </div>
                <div className="absolute bottom-6 right-6 bg-black/60 backdrop-blur-sm text-white px-4 py-2 text-xs tracking-widest font-serif">
                  From ${dest.priceFrom.toLocaleString()} / night
                </div>
              </div>
              <div className="flex items-center text-xs text-[#666] uppercase tracking-[0.2em] mb-2 gap-2">
                <MapPin size={12} /> {dest.location}
              </div>
              <h3 className="text-2xl font-serif font-light mb-3">{dest.name}</h3>
              <p className="text-sm text-[#555] leading-relaxed font-light mb-6 flex-grow">
                {dest.description}
              </p>
              <span className="text-xs uppercase tracking-[0.2em] font-medium flex items-center gap-2 group-hover:text-[#C5A880] transition-colors">
                Discover Property <ArrowRight size={14} />
              </span>
            </div>
          ))}
        </div>
      </section>

      {/* Philosophy Section */}
      <section id="philosophy" className="py-32 bg-[#1A1A1A] text-[#F8F6F0] px-6 lg:px-16">
        <div className="max-w-4xl mx-auto text-center">
          <p className="text-xs uppercase tracking-[0.3em] text-[#C5A880] mb-6 font-light">The Maison Ethos</p>
          <h2 className="text-4xl md:text-6xl font-serif font-light mb-10 leading-tight">
            "True luxury is not an indulgence; it is the absolute preservation of time, space, and quiet."
          </h2>
          <div className="w-16 h-[1px] bg-[#C5A880] mx-auto mb-10"></div>
          <p className="text-sm font-light tracking-wide leading-relaxed text-[#CCC] max-w-2xl mx-auto">
            Each Maison Noir property is selected for its architectural significance, profound privacy, and absolute harmony with its natural environment. We craft journeys that honor stillness.
          </p>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-[#161616] text-[#999] py-24 px-6 lg:px-16 border-t border-[#2A2A2A]">
        <div className="max-w-7xl mx-auto grid grid-cols-1 md:grid-cols-4 gap-12 mb-16">
          <div>
            <div className="text-2xl font-serif text-white tracking-[0.25em] uppercase mb-6">Maison Noir</div>
            <p className="text-xs font-light leading-relaxed">
              A curated collection of the world's most exceptional private sanctuaries and boutique retreats.
            </p>
          </div>
          <div>
            <h4 className="text-white text-xs uppercase tracking-[0.2em] mb-6">Sanctuaries</h4>
            <ul className="space-y-3 text-xs tracking-wider">
              <li><a href="#" className="hover:text-white transition-colors">St. Tropez</a></li>
              <li><a href="#" className="hover:text-white transition-colors">Zermatt</a></li>
              <li><a href="#" className="hover:text-white transition-colors">Kyoto</a></li>
              <li><a href="#" className="hover:text-white transition-colors">Venice</a></li>
            </ul>
          </div>
          <div>
            <h4 className="text-white text-xs uppercase tracking-[0.2em] mb-6">Experiences</h4>
            <ul className="space-y-3 text-xs tracking-wider">
              <li><a href="#" className="hover:text-white transition-colors">Private Aviation</a></li>
              <li><a href="#" className="hover:text-white transition-colors">Gastronomy</a></li>
              <li><a href="#" className="hover:text-white transition-colors">Architecture Tours</a></li>
              <li><a href="#" className="hover:text-white transition-colors">Wellness Retreats</a></li>
            </ul>
          </div>
          <div>
            <h4 className="text-white text-xs uppercase tracking-[0.2em] mb-6">Journal</h4>
            <ul className="space-y-3 text-xs tracking-wider">
              <li><a href="#" className="hover:text-white transition-colors">The Architecture of Silence</a></li>
              <li><a href="#" className="hover:text-white transition-colors">Slow Living in Kyoto</a></li>
              <li><a href="#" className="hover:text-white transition-colors">Alpine Modernism</a></li>
            </ul>
          </div>
        </div>
        <div className="max-w-7xl mx-auto pt-12 border-t border-[#2A2A2A] flex flex-col md:flex-row items-center justify-between text-xs tracking-widest">
          <p>&copy; 2026 Maison Noir Hospitality Group. All rights reserved.</p>
          <div className="flex space-x-8 mt-6 md:mt-0">
            <a href="#" className="hover:text-white transition-colors">Privacy Policy</a>
            <a href="#" className="hover:text-white transition-colors">Terms of Sanctuary</a>
            <a href="#" className="hover:text-white transition-colors">Concierge</a>
          </div>
        </div>
      </footer>
    </div>
  );
}
