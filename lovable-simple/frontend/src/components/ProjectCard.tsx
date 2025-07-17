import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { ExternalLink, GitFork } from "lucide-react";

interface ProjectCardProps {
  title: string;
  category: string;
  remixes: number;
  image: string;
  authorImage?: string;
  authorName?: string;
  link: string;
}

const ProjectCard = ({ title, category, remixes, image, authorImage, authorName, link }: ProjectCardProps) => {
  return (
    <Card className="project-card overflow-hidden glass border-white/10 hover:border-white/20 group cursor-pointer">
      <div className="relative aspect-video overflow-hidden">
        <img
          src={image}
          alt={title}
          className="w-full h-full object-cover transition-transform duration-300 group-hover:scale-105"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-black/50 via-transparent to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-300" />
        <div className="absolute top-4 right-4 opacity-0 group-hover:opacity-100 transition-opacity duration-300">
          <div className="flex gap-2">
            <div className="glass rounded-lg p-2">
              <ExternalLink className="h-4 w-4 text-white" />
            </div>
            <div className="glass rounded-lg p-2">
              <span className="text-white text-sm font-medium">Preview</span>
            </div>
          </div>
        </div>
      </div>
      
      <div className="p-6 space-y-4">
        <div className="flex items-start justify-between gap-4">
          <div className="space-y-2 flex-1">
            <h3 className="font-semibold text-lg leading-tight group-hover:text-primary transition-colors">
              {title}
            </h3>
            <Badge variant="secondary" className="text-xs">
              {category}
            </Badge>
          </div>
          
          {authorImage && (
            <Avatar className="h-8 w-8">
              <AvatarImage src={authorImage} alt={authorName} />
              <AvatarFallback>{authorName?.charAt(0)}</AvatarFallback>
            </Avatar>
          )}
        </div>
        
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <GitFork className="h-4 w-4" />
          <span>{remixes.toLocaleString()} Remixes</span>
        </div>
      </div>
    </Card>
  );
};

export default ProjectCard;