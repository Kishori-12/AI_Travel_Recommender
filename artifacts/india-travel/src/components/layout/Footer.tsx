import { Plane } from "lucide-react";
import { Link } from "wouter";

export function Footer() {
  return (
    <footer className="bg-background border-t border-white/5 py-12 mt-20">
      <div className="container mx-auto px-6 md:px-12">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          <div>
            <div className="flex items-center gap-2 mb-4">
              <Plane className="w-6 h-6 text-primary" />
              <span className="text-lg font-bold text-foreground">
                Incredible<span className="text-primary">India</span> AI
              </span>
            </div>
            <p className="text-muted-foreground text-sm max-w-xs">
              Your premium AI-powered travel companion for discovering India's most breathtaking destinations.
            </p>
          </div>
          
          <div>
            <h4 className="text-foreground font-semibold mb-4">Explore</h4>
            <ul className="space-y-2 text-sm text-muted-foreground">
              <li><Link href="/" className="hover:text-primary transition-colors cursor-pointer">Home</Link></li>
              <li><Link href="/recommend" className="hover:text-primary transition-colors cursor-pointer">Recommendations</Link></li>
              <li><Link href="/insights" className="hover:text-primary transition-colors cursor-pointer">Insights</Link></li>
            </ul>
          </div>

          <div>
            <h4 className="text-foreground font-semibold mb-4">Connect</h4>
            <p className="text-sm text-muted-foreground mb-2">Subscribe to our newsletter for travel inspiration.</p>
            <div className="flex gap-2">
              <input 
                type="email" 
                placeholder="Email address" 
                className="bg-card border border-white/10 rounded-md px-3 py-2 text-sm w-full focus:outline-none focus:border-primary text-foreground"
              />
              <button className="bg-primary text-primary-foreground px-4 py-2 rounded-md text-sm font-medium hover:bg-primary/90 transition-colors">
                Join
              </button>
            </div>
          </div>
        </div>
        
        <div className="border-t border-white/5 mt-12 pt-8 flex flex-col md:flex-row items-center justify-between text-xs text-muted-foreground">
          <p>© {new Date().getFullYear()} Incredible India AI. All rights reserved.</p>
          <div className="flex gap-4 mt-4 md:mt-0">
            <span className="hover:text-foreground cursor-pointer">Privacy Policy</span>
            <span className="hover:text-foreground cursor-pointer">Terms of Service</span>
          </div>
        </div>
      </div>
    </footer>
  );
}
