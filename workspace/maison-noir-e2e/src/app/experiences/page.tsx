import Header from '@/components/Header';
import Footer from '@/components/Footer';
import Link from 'next/link';
import { Compass, Utensils, Sparkles, Mountain, Waves, Wine } from 'lucide-react';

const experiencesList = [
  {
    id: 'private-dining',
    title: 'Private Culinary Artistry',
    category: 'Gastronomy',
    description: 'Michelin-starred private chefs curate bespoke menus sourced from local organic biodynamic farms, paired with rare vintage reserves from our private cellars.',
    image: 'https://images.unsplash.com/photo-1555396273-367ea4eb4db5?auto=format&fit=crop&w=1200&q=80',
    duration: 'Bespoke / Evening',
    icon: Utensils
  },
  {
    id: 'alpine-wellness',
    title: 'Holistic Alpine Wellness',
    category: 'Sanctuary & Spa',
    description: 'Immersive thermal mineral bathing, private yoga masters at sunrise, and customized botanical treatments designed to restore deep cellular equilibrium.',
    image: 'https://images.unsplash.com/photo-1540555700478-4be289fbecef?auto=format&fit=crop&w=1200&q=80',
    duration: 'Full Day / Multi-Day',
    icon: Sparkles
  },
  {
    id: 'architectural-tours',
    title: 'Private Architectural Expeditions',
    category: 'Culture & Design',
    description: 'Private helicopter and chauffeur-driven tours exploring hidden modernist masterpieces, private sculpture gardens, and avant-garde design studios.',
    image: 'https://images.unsplash.com/photo-1600585154340-be6161a56a0c?auto=format&fit=crop&w=1200&q=80',
    duration: 'Full Day',
    icon: Compass
  },
  {
    id: 'high-alpine-adventure',
    title: 'Glacial Heli-Skiing & Exploration',
    category: 'Adventure',
    description: 'Accompanied by elite IFMGA mountain guides, access untouched powder bowls and dramatic alpine ridges followed by fireside champagne.',
    image: 'https://images.unsplash.com/photo-1551698618-1dfe5d97d256?auto=format&fit=crop&w=1200&q=80',
    duration: 'Full Day',
    icon: Mountain
  },
  {
    id: 'coastal-yachting',
    title: 'Private Mediterranean Yachting',
    category: 'Maritime',
    description: 'Charter our classic wooden sailing yachts to discover secluded coves, private marine reserves, and undisturbed coastal hideaways.',
    image: 'https://images.unsplash.com/photo-1500375592092-40eb2168fd21?auto=format&fit=crop&w=1200&q=80',
    duration: 'Full Day',
    icon: Waves
  },
  {
    id: 'sommelier-masterclass',
    title: 'Rare Vineyard & Cellar Tastings',
    category: 'Sommelier',
    description: 'Intimate tastings with world-renowned master sommeliers exploring Grand Cru Burgundies, rare Super Tuscans, and ancient volcanic varietals.',
    image: 'https://images.unsplash.com/photo-1510812431401-41d2bd2722f3?auto=format&fit=crop&w=1200&q=80',
    duration: '3 Hours',
    icon: Wine
  }
];

export default function ExperiencesPage() {
  return (
    <div className="min-h-screen flex flex-col bg-[#FBF9F5] text-[#121212]">
      <Header />
      
      <main className="flex-grow pt-24 pb-28">
        {/* Page Header */}
        <div className="max-w-5xl mx-auto px-6 sm:px-8 text-center mb-20">
          <span className="text-xs uppercase tracking-[0.3em] text-[#78350F] font-semibold block mb-4">Signature Offerings</span>
          <h1 className="text-4xl sm:text-6xl font-serif font-light tracking-tight text-[#121212] mb-6 leading-[1.1]">
            Curated Experiences
          </h1>
          <p className="text-lg sm:text-xl text-[#444] font-light leading-relaxed max-w-2xl mx-auto">
            Beyond exceptional sanctuaries, we craft transcendent moments tailored entirely to your desires, paced for slow living and profound discovery.
          </p>
        </div>

        {/* Experiences Grid */}
        <div className="max-w-7xl mx-auto px-6 sm:px-8 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-10">
          {experiencesList.map((exp) => {
            const Icon = exp.icon;
            return (
              <div key={exp.id} className="bg-[#F2EDE4]/50 border border-[#E8E2D5] flex flex-col overflow-hidden group hover:border-[#8C6D48] transition-all">
                <div className="h-72 overflow-hidden relative bg-[#EAE6DF]">
                  <img
                    src={exp.image}
                    alt={exp.title}
                    className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-700"
                  />
                  <div className="absolute top-4 left-4 bg-[#FBF9F5]/90 backdrop-blur-sm px-3 py-1.5 text-[11px] uppercase tracking-wider font-medium text-[#121212]">
                    {exp.category}
                  </div>
                </div>
                <div className="p-8 flex flex-col flex-grow justify-between space-y-6">
                  <div>
                    <div className="flex items-center gap-2 text-xs uppercase tracking-widest text-[#78350F] font-medium mb-2">
                      <Icon className="w-4 h-4" /> {exp.duration}
                    </div>
                    <h3 className="text-2xl font-serif font-light text-[#121212] mb-3">{exp.title}</h3>
                    <p className="text-[#555] font-light text-sm leading-relaxed">{exp.description}</p>
                  </div>
                  <div className="pt-4 border-t border-[#E8E2D5]">
                    <Link
                      href="/booking"
                      className="inline-flex items-center text-xs uppercase tracking-widest font-medium text-[#121212] hover:text-[#78350F] transition-colors"
                    >
                      Inquire with Concierge &rarr;
                    </Link>
                  </div>
                </div>
              </div>
            );
          })}
        </div>

        {/* Private Request Banner */}
        <div className="max-w-5xl mx-auto px-6 sm:px-8 mt-24">
          <div className="bg-[#121212] text-[#FBF9F5] p-12 text-center space-y-6 relative overflow-hidden">
            <div className="relative z-10 max-w-2xl mx-auto space-y-4">
              <span className="text-xs uppercase tracking-[0.3em] text-[#E5B25D] font-semibold block">Tailored Itineraries</span>
              <h2 className="text-3xl font-serif font-light">Have a specific vision in mind?</h2>
              <p className="text-[#CCC] font-light text-sm leading-relaxed">
                Our private concierge service specializes in orchestrating highly complex requests—from private island buyouts to bespoke cultural access.
              </p>
              <div className="pt-4">
                <Link
                  href="/booking"
                  className="inline-block bg-[#FBF9F5] text-[#121212] px-8 py-4 text-xs uppercase tracking-widest font-medium hover:bg-white transition-all"
                >
                  Contact Private Concierge
                </Link>
              </div>
            </div>
          </div>
        </div>
      </main>

      <Footer />
    </div>
  );
}
