import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Paperclip, Globe, ArrowUp } from "lucide-react";

const HeroSection = () => {
  return (
    <div className="min-h-screen gradient-lovable flex flex-col items-center justify-center px-4 py-20">
      <div className="max-w-4xl mx-auto text-center space-y-8 animate-fade-in-up">
        {/* Main heading */}
        <div className="space-y-4">
          <h1 className="text-5xl md:text-7xl font-bold text-white leading-tight">
            Build something
            <span className="block bg-gradient-to-r from-white via-blue-100 to-purple-100 bg-clip-text text-transparent">
              Lovable
            </span>
          </h1>
          <p className="text-xl md:text-2xl text-white/90 max-w-2xl mx-auto leading-relaxed">
            Create apps and websites by chatting with AI
          </p>
        </div>

        {/* Search input */}
        <div className="max-w-2xl mx-auto animate-float">
          <div className="glass rounded-2xl p-6 shadow-2xl">
            <div className="relative">
              <Input
                placeholder="Ask Lovable to create a landing page for"
                className="w-full h-14 pl-4 pr-32 text-lg border-input-border rounded-xl bg-input/50 placeholder:text-muted-foreground/70 focus:ring-2 focus:ring-primary/50 focus:border-transparent transition-all duration-300"
              />
              <div className="absolute right-3 top-1/2 -translate-y-1/2 flex items-center gap-2">
                <Button
                  variant="ghost"
                  size="sm"
                  className="h-8 w-8 p-0 text-muted-foreground hover:text-foreground hover:bg-muted/50"
                >
                  <Paperclip className="h-4 w-4" />
                </Button>
                <Button
                  variant="ghost"
                  size="sm"
                  className="h-8 w-8 p-0 text-muted-foreground hover:text-foreground hover:bg-muted/50"
                >
                  <Globe className="h-4 w-4" />
                </Button>
                <Button
                  size="sm"
                  className="h-8 w-8 p-0 bg-primary hover:bg-primary/90 text-primary-foreground rounded-full shadow-lg hover:shadow-xl transition-all duration-300"
                >
                  <ArrowUp className="h-4 w-4" />
                </Button>
              </div>
            </div>
            
            <div className="flex items-center gap-4 mt-4 text-sm text-muted-foreground">
              <div className="flex items-center gap-2">
                <Paperclip className="h-4 w-4" />
                <span>Attach</span>
              </div>
              <div className="flex items-center gap-2">
                <Globe className="h-4 w-4" />
                <span>Public</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default HeroSection;