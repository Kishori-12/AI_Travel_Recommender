import { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useLocation } from "wouter";
import { Sparkles, Compass, Zap, MapPin } from "lucide-react";
import { PageTransition } from "../components/layout/PageTransition";
import { destinations } from "../data/destinations";

const heroSlides = [
  { id: 1, image: "/images/taj-mahal.png", title: "Taj Mahal", subtitle: "Golden Hour" },
  { id: 2, image: "/images/goa.png", title: "Goa", subtitle: "Tropical Sunset" },
  { id: 3, image: "/images/leh.png", title: "Leh Ladakh", subtitle: "Dramatic Skies" },
  { id: 4, image: "/images/kerala.png", title: "Kerala", subtitle: "Serene Backwaters" }
];

export function Home() {
  const [, setLocation] = useLocation();
  const [currentSlide, setCurrentSlide] = useState(0);

  useEffect(() => {
    const interval = setInterval(() => {
      setCurrentSlide((prev) => (prev + 1) % heroSlides.length);
    }, 4000);
    return () => clearInterval(interval);
  }, []);

  return (
    <PageTransition>
      {/* Hero Section */}
      <section className="relative h-[100dvh] w-full overflow-hidden flex items-center justify-center">
        <AnimatePresence initial={false}>
          <motion.img
            key={currentSlide}
            src={heroSlides[currentSlide].image}
            alt={heroSlides[currentSlide].title}
            className="absolute inset-0 w-full h-full object-cover object-center"
            initial={{ opacity: 0, scale: 1.05 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 1.5, ease: "easeInOut" }}
          />
        </AnimatePresence>
        
        {/* Overlay */}
        <div className="absolute inset-0 bg-gradient-to-b from-background/40 via-background/20 to-background" />

        <div className="relative z-10 text-center px-6 max-w-4xl mx-auto mt-20">
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8, delay: 0.2 }}
          >
            <span className="inline-block py-1 px-3 rounded-full glass text-primary font-medium text-sm mb-6 tracking-widest uppercase">
              AI Travel Companion
            </span>
            <h1 className="text-5xl md:text-7xl font-bold text-white mb-6 leading-tight">
              Explore <span className="text-primary">Incredible India</span> with AI
            </h1>
            <p className="text-lg md:text-2xl text-white/80 mb-10 max-w-2xl mx-auto font-light">
              Smart travel recommendations tailored just for you. Discover breathtaking destinations with a touch of magic.
            </p>
            <button 
              onClick={() => setLocation("/recommend")}
              className="bg-primary text-primary-foreground hover:bg-primary/90 px-8 py-4 rounded-full text-lg font-semibold transition-all transform hover:scale-105 hover:shadow-glow-heritage flex items-center gap-2 mx-auto"
              data-testid="button-get-started"
            >
              Get Started <Sparkles className="w-5 h-5" />
            </button>
          </motion.div>
        </div>

        {/* Slide Indicators */}
        <div className="absolute bottom-10 left-0 right-0 flex justify-center gap-3 z-10">
          {heroSlides.map((_, idx) => (
            <button
              key={idx}
              className={`h-1.5 rounded-full transition-all duration-300 ${
                idx === currentSlide ? "w-8 bg-primary" : "w-3 bg-white/50"
              }`}
              onClick={() => setCurrentSlide(idx)}
            />
          ))}
        </div>
      </section>

      {/* Features Section */}
      <section className="py-24 bg-background">
        <div className="container mx-auto px-6 md:px-12">
          <div className="text-center mb-16">
            <h2 className="text-3xl md:text-4xl font-bold mb-4">Why Use Us</h2>
            <div className="w-20 h-1 bg-primary mx-auto rounded-full" />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-10">
            {[
              { icon: Zap, title: "AI-Powered", desc: "Our advanced AI analyzes your preferences to find the perfect match." },
              { icon: Compass, title: "Personalized", desc: "Recommendations tailored to your budget, interests, and season." },
              { icon: Sparkles, title: "Instant Results", desc: "Get curated travel itineraries and destination details in seconds." }
            ].map((feature, idx) => (
              <motion.div 
                key={idx}
                className="glass p-8 rounded-2xl text-center hover:-translate-y-2 transition-transform duration-300"
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: idx * 0.1 }}
              >
                <div className="w-16 h-16 rounded-full bg-primary/10 flex items-center justify-center mx-auto mb-6">
                  <feature.icon className="w-8 h-8 text-primary" />
                </div>
                <h3 className="text-xl font-semibold mb-3">{feature.title}</h3>
                <p className="text-muted-foreground">{feature.desc}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Top Destinations Section */}
      <section className="py-24 bg-card/30">
        <div className="container mx-auto px-6 md:px-12">
          <div className="flex flex-col md:flex-row md:items-end justify-between mb-12 gap-6">
            <div>
              <h2 className="text-3xl md:text-4xl font-bold mb-4">Top Destinations</h2>
              <div className="w-20 h-1 bg-primary rounded-full mb-4" />
              <p className="text-muted-foreground max-w-xl">
                Discover the most loved places in India, from pristine beaches to majestic mountains.
              </p>
            </div>
            <button 
              onClick={() => setLocation("/results")}
              className="text-primary hover:text-primary/80 font-medium flex items-center gap-2 group"
            >
              View all destinations <MapPin className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
            </button>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-8">
            {destinations.slice(0, 6).map((dest, idx) => (
              <motion.div
                key={dest.id}
                initial={{ opacity: 0, scale: 0.95 }}
                whileInView={{ opacity: 1, scale: 1 }}
                viewport={{ once: true }}
                transition={{ delay: idx * 0.1 }}
                className="group relative h-80 rounded-2xl overflow-hidden cursor-pointer"
                onClick={() => setLocation(`/results?type=${dest.type}`)}
              >
                <img 
                  src={dest.image} 
                  alt={dest.name} 
                  className="absolute inset-0 w-full h-full object-cover transition-transform duration-700 group-hover:scale-110"
                />
                <div className="absolute inset-0 bg-gradient-to-t from-black/80 via-black/20 to-transparent" />
                <div className="absolute bottom-0 left-0 p-6 w-full">
                  <span className="inline-block px-3 py-1 bg-primary/20 backdrop-blur-md text-primary border border-primary/20 rounded-full text-xs font-medium mb-3">
                    {dest.type}
                  </span>
                  <h3 className="text-2xl font-bold text-white mb-1 group-hover:text-primary transition-colors">{dest.name}</h3>
                  <div className="flex items-center text-white/80 text-sm">
                    <MapPin className="w-4 h-4 mr-1" /> India
                  </div>
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      </section>
    </PageTransition>
  );
}
