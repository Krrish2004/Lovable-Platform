import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import ProjectCard from "./ProjectCard";
import { ChevronDown, ExternalLink } from "lucide-react";

const categories = [
  "Popular",
  "Discover", 
  "Internal Tools",
  "Website",
  "Personal",
  "Consumer App",
  "B2B App",
  "Prototype"
];

const sampleProjects = [
  {
    title: "pulse-robot-template",
    category: "Website",
    remixes: 14791,
    image: "https://images.unsplash.com/photo-1555066931-4365d14bab8c?w=600&h=400&fit=crop",
    authorImage: "https://images.unsplash.com/photo-1472099645785-5658abf4ff4e?w=32&h=32&fit=crop&crop=face",
    authorName: "John Doe",
    link: "#"
  },
  {
    title: "cryptocurrency-trading-dashboard",
    category: "Website", 
    remixes: 10066,
    image: "https://images.unsplash.com/photo-1611974789855-9c2a0a7236a3?w=600&h=400&fit=crop",
    authorImage: "https://images.unsplash.com/photo-1494790108755-2616b332c2b7?w=32&h=32&fit=crop&crop=face",
    authorName: "Jane Smith",
    link: "#"
  },
  {
    title: "wrlds-ai-integration",
    category: "Website",
    remixes: 6200,
    image: "https://images.unsplash.com/photo-1677442136019-21780ecad995?w=600&h=400&fit=crop",
    authorImage: "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=32&h=32&fit=crop&crop=face",
    authorName: "Mike Johnson",
    link: "#"
  },
  {
    title: "crypto-trade-template",
    category: "B2B App",
    remixes: 8547,
    image: "https://images.unsplash.com/photo-1559526324-4b87b5e36e44?w=600&h=400&fit=crop",
    authorImage: "https://images.unsplash.com/photo-1438761681033-6461ffad8d80?w=32&h=32&fit=crop&crop=face",
    authorName: "Sarah Wilson",
    link: "#"
  },
  {
    title: "modern-portfolio-site",
    category: "Personal",
    remixes: 5432,
    image: "https://images.unsplash.com/photo-1460925895917-afdab827c52f?w=600&h=400&fit=crop",
    authorImage: "https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=32&h=32&fit=crop&crop=face",
    authorName: "Alex Brown",
    link: "#"
  },
  {
    title: "task-management-app",
    category: "Internal Tools",
    remixes: 4210,
    image: "https://images.unsplash.com/photo-1611224923853-80b023f02d71?w=600&h=400&fit=crop",
    authorImage: "https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=32&h=32&fit=crop&crop=face",
    authorName: "Emma Davis",
    link: "#"
  }
];

const CommunitySection = () => {
  return (
    <div className="min-h-screen bg-background py-20 px-4">
      <div className="max-w-7xl mx-auto">
        {/* Section header */}
        <div className="mb-12">
          <h2 className="text-3xl md:text-4xl font-bold mb-8">From the Community</h2>
          
          {/* Category filters */}
          <div className="flex flex-wrap items-center gap-3 mb-8">
            <div className="flex items-center gap-2">
              <Badge variant="outline" className="bg-background border-border">
                Popular
              </Badge>
              <ChevronDown className="h-4 w-4 text-muted-foreground" />
            </div>
            
            {categories.slice(1).map((category) => (
              <Button
                key={category}
                variant="ghost"
                size="sm"
                className="text-muted-foreground hover:text-foreground hover:bg-muted/50"
              >
                {category}
              </Button>
            ))}
            
            <Button
              variant="ghost"
              size="sm"
              className="text-primary hover:text-primary hover:bg-primary/10 ml-auto"
            >
              View All
              <ExternalLink className="h-4 w-4 ml-2" />
            </Button>
          </div>
        </div>

        {/* Projects grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {sampleProjects.map((project, index) => (
            <div key={project.title} className="animate-fade-in-up" style={{ animationDelay: `${index * 0.1}s` }}>
              <ProjectCard {...project} />
            </div>
          ))}
        </div>

        {/* Load more button */}
        <div className="text-center mt-12">
          <Button 
            variant="outline" 
            size="lg"
            className="bg-background border-border hover:bg-muted/50"
          >
            Load More Projects
          </Button>
        </div>
      </div>
    </div>
  );
};

export default CommunitySection;