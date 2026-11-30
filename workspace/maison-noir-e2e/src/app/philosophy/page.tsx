import Header from '@/components/Header';
import Footer from '@/components/Footer';
import Link from 'next/link';

export default function PhilosophyPage() {
  return (
    <div className="min-h-screen flex flex-col bg-[#FBF9F5] text-[#121212]">
      <Header />
      
      <main className="flex-grow pt-24 pb-24">
        {/* Hero Section */}
        <div className="max-w-5xl mx-auto px-6 sm:px-8 text-center mb-20">
          <span className="text-xs uppercase tracking-[0.3em] text-[#78350F] font-semibold block mb-4">Our Manifesto</span>
          <h1 className="text-4xl sm:text-6xl font-serif font-light tracking-tight text-[#121212] mb-8 leading-[1.15]">
            The Architecture of Silence & Slow Living
          </h1>
          <p className="text-lg sm:text-xl text-[#444] font-light leading-relaxed max-w-3xl mx-auto">
            At Maison Noir, luxury is not excess. It is space, absolute privacy, uncompromising craftsmanship, and time restored to the traveler.
          </p>
        </div>

        {/* Cinematic Imagery Banner */}
        <div className="max-w-7xl mx-auto px-6 sm:px-8 mb-24">
          <div className="h-[500px] overflow-hidden bg-[#EAE6DF]">
            <img 
              src="https://images.unsplash.com/photo-1600585154340-be6161a56a0c?auto=format&fit=crop&w=1920&q=80" 
              alt="Maison Noir Architecture" 
              className="w-full h-full object-cover"
            />
          </div>
        </div>

        {/* Pillars Section */}
        <div className="max-w-6xl mx-auto px-6 sm:px-8 grid grid-cols-1 md:grid-cols-3 gap-12 mb-28">
          <div className="space-y-4 p-8 bg-[#F2EDE4]/60 border border-[#E8E2D5]">
            <span className="text-xs uppercase tracking-widest text-[#78350F] font-medium block">01 / Sanctuary</span>
            <h3 className="text-2xl font-serif font-light text-[#121212]">Absolute Privacy</h3>
            <p className="text-[#555] font-light leading-relaxed text-sm">
              Every property in our collection is sited for seclusion. Nestled within private alpine forests, secluded clifftops, or walled Mediterranean olive groves, your retreat remains entirely undisturbed.
            </p>
          </div>
          <div className="space-y-4 p-8 bg-[#F2EDE4]/60 border border-[#E8E2D5]">
            <span className="text-xs uppercase tracking-widest text-[#78350F] font-medium block">02 / Craft</span>
            <h3 className="text-2xl font-serif font-light text-[#121212]">Modernist Integrity</h3>
            <p className="text-[#555] font-light leading-relaxed text-sm">
              We commission visionary architects who honor local vernacular while embracing clean lines, board-formed concrete, natural tadelakt, and floor-to-ceiling glass that blurs indoor and outdoor boundaries.
            </p>
          </div>
          <div className="space-y-4 p-8 bg-[#F2EDE4]/60 border border-[#E8E2D5]">
            <span className="text-xs uppercase tracking-widest text-[#78350F] font-medium block">03 / Service</span>
            <h3 className="text-2xl font-serif font-light text-[#121212]">Anticipatory Hospitality</h3>
            <p className="text-[#555] font-light leading-relaxed text-sm">
              Our service model is invisible yet ever-present. Dedicated private hosts and private chefs curate your stay around your natural rhythm, without rigid schedules or intrusive protocols.
            </p>
          </div>
        </div>

        {/* Call to Action */}
        <div className="max-w-4xl mx-auto px-6 sm:px-8 text-center bg-[#F2EDE4] py-20 border border-[#E8E2D5]">
          <h2 className="text-3xl font-serif font-light text-[#121212] mb-6">Experience Maison Noir</h2>
          <p className="text-[#555] font-light max-w-xl mx-auto mb-8 text-sm leading-relaxed">
            Begin your journey with our collection of rare architectural estates across the globe.
          </p>
          <div className="flex justify-center gap-4">
            <Link href="/destinations" className="bg-[#121212] text-[#FBF9F5] px-8 py-4 text-xs uppercase tracking-widest font-medium hover:bg-[#2A2A2A] transition-all">
              Explore Destinations
            </Link>
          </div>
        </div>
      </main>

      <Footer />
    </div>
  );
}
