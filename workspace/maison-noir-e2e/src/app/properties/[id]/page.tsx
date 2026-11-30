import { notFound } from 'next/navigation';
import { properties } from '@/data';
import Header from '@/components/Header';
import Footer from '@/components/Footer';
import Link from 'next/link';
import { MapPin, Users, Bed, Bath, ArrowLeft, Check, Calendar, Maximize2 } from 'lucide-react';

interface PageProps {
  params: Promise<{ id: string }>;
}

export async function generateStaticParams() {
  return properties.map((p) => ({
    id: p.id,
  }));
}

export default async function PropertyDetailPage({ params }: PageProps) {
  const resolvedParams = await params;
  const property = properties.find((p) => p.id === resolvedParams.id);

  if (!property) {
    notFound();
  }

  return (
    <div className="min-h-screen flex flex-col bg-[#FBF9F5] text-[#121212]">
      <Header />
      
      <main className="flex-grow pt-24 pb-20">
        {/* Breadcrumb / Back */}
        <div className="max-w-7xl mx-auto px-6 sm:px-8 py-4">
          <Link href="/destinations" className="inline-flex items-center text-xs uppercase tracking-widest text-[#555] hover:text-[#121212] transition-colors">
            <ArrowLeft className="w-4 h-4 mr-2" /> Back to Destinations
          </Link>
        </div>

        {/* Hero Section */}
        <div className="max-w-7xl mx-auto px-6 sm:px-8 mb-12">
          <div className="flex flex-col md:flex-row md:items-end justify-between gap-6 mb-8">
            <div>
              <span className="text-xs uppercase tracking-[0.25em] text-[#78350F] font-semibold block mb-2">{property.location} &bull; {property.category}</span>
              <h1 className="text-4xl sm:text-5xl font-serif font-light tracking-tight text-[#121212]">{property.name}</h1>
              <p className="text-neutral-600 font-light mt-2 max-w-xl">{property.tagline}</p>
            </div>
            <div className="flex items-center gap-6">
              <div className="text-right">
                <span className="text-xs uppercase tracking-wider text-[#777] block">From</span>
                <span className="text-2xl font-serif text-[#121212]">${property.pricePerNight.toLocaleString()} <span className="text-sm font-sans text-[#555]">/ night</span></span>
              </div>
              <Link href={`/booking?property=${property.id}`} className="bg-[#121212] hover:bg-[#2A2A2A] text-[#FBF9F5] px-8 py-4 text-xs uppercase tracking-widest font-medium transition-all shadow-sm">
                Reserve Sanctuary
              </Link>
            </div>
          </div>

          {/* Immersive Gallery */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 h-[550px]">
            <div className="md:col-span-2 relative h-full overflow-hidden bg-[#EAE6DF]">
              <img src={property.heroImage} alt={property.name} className="w-full h-full object-cover hover:scale-105 transition-transform duration-700" />
            </div>
            <div className="grid grid-rows-2 gap-4 h-full">
              <div className="relative overflow-hidden bg-[#EAE6DF]">
                <img src={property.gallery[1] || property.heroImage} alt="Detail" className="w-full h-full object-cover hover:scale-105 transition-transform duration-700" />
              </div>
              <div className="relative overflow-hidden bg-[#EAE6DF]">
                <img src={property.gallery[2] || property.heroImage} alt="Detail" className="w-full h-full object-cover hover:scale-105 transition-transform duration-700" />
              </div>
            </div>
          </div>
        </div>

        {/* Property Content & Details */}
        <div className="max-w-7xl mx-auto px-6 sm:px-8 grid grid-cols-1 lg:grid-cols-3 gap-16">
          <div className="lg:col-span-2 space-y-12">
            <div>
              <h2 className="text-2xl font-serif font-light text-[#121212] mb-6 pb-4 border-b border-[#EAE6DF]">Overview</h2>
              <p className="text-[#444] leading-relaxed text-lg font-light">{property.description}</p>
              <p className="text-[#555] leading-relaxed font-light mt-4">{property.longDescription}</p>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-6 py-8 border-y border-[#EAE6DF]">
              <div className="flex items-center gap-3">
                <Users className="w-5 h-5 text-[#666]" />
                <div>
                  <span className="block text-xs uppercase tracking-wider text-[#777]">Guests</span>
                  <span className="text-sm font-medium text-[#121212]">Up to {property.maxGuests}</span>
                </div>
              </div>
              <div className="flex items-center gap-3">
                <Bed className="w-5 h-5 text-[#666]" />
                <div>
                  <span className="block text-xs uppercase tracking-wider text-[#777]">Bedrooms</span>
                  <span className="text-sm font-medium text-[#121212]">{property.bedrooms} Suites</span>
                </div>
              </div>
              <div className="flex items-center gap-3">
                <Bath className="w-5 h-5 text-[#666]" />
                <div>
                  <span className="block text-xs uppercase tracking-wider text-[#777]">Bathrooms</span>
                  <span className="text-sm font-medium text-[#121212]">{property.bathrooms} Baths</span>
                </div>
              </div>
              <div className="flex items-center gap-3">
                <Maximize2 className="w-5 h-5 text-[#666]" />
                <div>
                  <span className="block text-xs uppercase tracking-wider text-[#777]">Area</span>
                  <span className="text-sm font-medium text-[#121212]">{property.sqm} sqm</span>
                </div>
              </div>
            </div>

            <div>
              <h2 className="text-2xl font-serif font-light text-[#121212] mb-6 pb-4 border-b border-[#EAE6DF]">Architecture & Design</h2>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-6 mb-6 p-6 bg-[#F2EDE4]/60 border border-[#E8E2D5]">
                <div>
                  <span className="text-xs uppercase tracking-wider text-[#777] block mb-1">Architectural Style</span>
                  <span className="font-serif text-lg text-[#121212]">{property.architecturalStyle}</span>
                </div>
                <div>
                  <span className="text-xs uppercase tracking-wider text-[#777] block mb-1">Architect</span>
                  <span className="font-serif text-lg text-[#121212]">{property.architect}</span>
                </div>
                <div>
                  <span className="text-xs uppercase tracking-wider text-[#777] block mb-1">Year Realized</span>
                  <span className="font-serif text-lg text-[#121212]">{property.yearBuilt}</span>
                </div>
              </div>
              <p className="text-[#444] leading-relaxed font-light">
                Conceived as an extension of the surrounding topography, {property.name} marries raw organic materials with uncompromising modernist precision. Floor-to-ceiling structural glazing frames unobstructed vistas, while interior palettes of tadelakt plaster, brushed French oak, and honed volcanic stone foster profound tranquility.
              </p>
            </div>

            <div>
              <h2 className="text-2xl font-serif font-light text-[#121212] mb-6 pb-4 border-b border-[#EAE6DF]">Amenities & Services</h2>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {property.amenities.map((amenity, idx) => (
                  <div key={idx} className="flex items-start gap-3 p-4 bg-[#F2EDE4]/60 border border-[#E8E2D5]">
                    <Check className="w-4 h-4 text-[#78350F] mt-1 flex-shrink-0" />
                    <div>
                      <span className="text-sm text-[#121212] font-medium block">{amenity.title}</span>
                      <span className="text-xs text-[#666] font-light">{amenity.description}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Sidebar Booking Card */}
          <div className="space-y-8">
            <div className="bg-[#F2EDE4]/80 border border-[#E8E2D5] p-8 sticky top-28 shadow-sm">
              <h3 className="text-xl font-serif font-light text-[#121212] mb-4">Inquire & Reserve</h3>
              <p className="text-xs text-[#555] mb-6 leading-relaxed">
                Every reservation includes private airport transfers, dedicated butler service, and tailored itinerary curation.
              </p>
              
              <div className="space-y-4 mb-6">
                <div>
                  <label className="block text-xs uppercase tracking-wider text-[#666] mb-2">Selected Sanctuary</label>
                  <div className="p-3 bg-[#FBF9F5] border border-[#E8E2D5] text-sm font-medium text-[#121212]">{property.name}</div>
                </div>
                <div>
                  <label className="block text-xs uppercase tracking-wider text-[#666] mb-2">Rate</label>
                  <div className="p-3 bg-[#FBF9F5] border border-[#E8E2D5] text-sm text-[#121212]">${property.pricePerNight.toLocaleString()} USD / night</div>
                </div>
              </div>

              <Link href={`/booking?property=${property.id}`} className="w-full block text-center bg-[#121212] hover:bg-[#2A2A2A] text-[#FBF9F5] py-4 text-xs uppercase tracking-widest font-medium transition-all">
                Proceed to Reservation
              </Link>
              
              <div className="mt-6 pt-6 border-t border-[#E8E2D5] text-center">
                <span className="text-[11px] text-[#666] uppercase tracking-wider block">Concierge Desk</span>
                <a href="tel:+41228193000" className="text-xs font-serif text-[#121212] hover:underline mt-1 inline-block">+41 22 819 3000</a>
              </div>
            </div>
          </div>
        </div>
      </main>

      <Footer />
    </div>
  );
}
