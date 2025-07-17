export interface ProjectFile {
  name: string;
  content: string;
  type: string;
}

export interface GeneratedProject {
  project_id: string;
  files: ProjectFile[];
  description: string;
  prompt: string;
}

export interface GenerateRequest {
  prompt: string;
}

class ApiService {
  private baseUrl = '/api';

  async generateWebsite(prompt: string): Promise<GeneratedProject> {
    const response = await fetch(`${this.baseUrl}/generate/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ prompt }),
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    return response.json();
  }

  async getProject(projectId: string): Promise<GeneratedProject> {
    const response = await fetch(`${this.baseUrl}/projects/${projectId}/`);
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    return response.json();
  }

  async listProjects(): Promise<{ projects: any[] }> {
    const response = await fetch(`${this.baseUrl}/projects/`);
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    return response.json();
  }
}

export const apiService = new ApiService(); 