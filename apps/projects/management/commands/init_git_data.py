"""
Django management command to initialize sample git data for testing.
"""

import hashlib
import uuid
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from apps.projects.models import (
    Project, ProjectBranch, ProjectCommit, ProjectTag,
    ProjectPullRequest, ProjectFileVersion, ProjectFile
)

User = get_user_model()


class Command(BaseCommand):
    help = 'Initialize sample git data for testing version control features'

    def add_arguments(self, parser):
        parser.add_argument(
            '--project-id',
            type=str,
            help='Project ID to initialize git data for',
        )

    def handle(self, *args, **options):
        project_id = options.get('project_id')
        
        if project_id:
            try:
                project = Project.objects.get(id=project_id)
            except Project.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(f'Project with ID {project_id} not found')
                )
                return
        else:
            # Get the first available project
            project = Project.objects.first()
            if not project:
                self.stdout.write(
                    self.style.ERROR('No projects found. Create a project first.')
                )
                return

        self.stdout.write(f'Initializing git data for project: {project.name}')

        # Get the project owner or first user
        user = project.owner if project.owner else User.objects.first()
        if not user:
            self.stdout.write(
                self.style.ERROR('No users found. Create a user first.')
            )
            return

        # Create default branches
        main_branch = self.create_branch(project, user, 'main', 'Main development branch', is_default=True)
        develop_branch = self.create_branch(project, user, 'develop', 'Development branch')
        feature_branch = self.create_branch(project, user, 'feature/user-auth', 'User authentication feature')

        # Create sample commits
        initial_commit = self.create_commit(
            project, main_branch, user,
            'Initial commit',
            'Set up project structure and basic configuration',
            {'README.md': {'content': '# Project\n\nInitial setup', 'change_type': 'added', 'additions': 2, 'deletions': 0}}
        )

        setup_commit = self.create_commit(
            project, main_branch, user,
            'Add project configuration',
            'Added package.json, tsconfig, and basic setup files',
            {
                'package.json': {'content': '{\n  "name": "project",\n  "version": "1.0.0"\n}', 'change_type': 'added', 'additions': 4, 'deletions': 0},
                'tsconfig.json': {'content': '{\n  "compilerOptions": {\n    "target": "ES2020"\n  }\n}', 'change_type': 'added', 'additions': 5, 'deletions': 0}
            }
        )

        feature_commit = self.create_commit(
            project, feature_branch, user,
            'Implement user authentication',
            'Added login, registration, and JWT token handling',
            {
                'src/auth/login.ts': {'content': 'export const login = () => {}', 'change_type': 'added', 'additions': 1, 'deletions': 0},
                'src/auth/register.ts': {'content': 'export const register = () => {}', 'change_type': 'added', 'additions': 1, 'deletions': 0}
            }
        )

        # Update branch heads
        main_branch.head_commit = setup_commit
        main_branch.save()
        
        feature_branch.head_commit = feature_commit
        feature_branch.save()

        # Create tags
        v1_tag = self.create_tag(project, user, setup_commit, 'v1.0.0', 'release', 'First stable release')
        beta_tag = self.create_tag(project, user, feature_commit, 'v1.1.0-beta', 'prerelease', 'Beta release with authentication')

        # Create a pull request
        pr = self.create_pull_request(
            project, user, feature_branch, main_branch,
            'Add user authentication system',
            'This PR implements a complete user authentication system with login, registration, and JWT token handling.'
        )

        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully initialized git data for project {project.name}:\n'
                f'  - {ProjectBranch.objects.filter(project=project).count()} branches\n'
                f'  - {ProjectCommit.objects.filter(project=project).count()} commits\n'
                f'  - {ProjectTag.objects.filter(project=project).count()} tags\n'
                f'  - {ProjectPullRequest.objects.filter(project=project).count()} pull requests'
            )
        )

    def create_branch(self, project, user, name, description, is_default=False):
        """Create a project branch"""
        branch, created = ProjectBranch.objects.get_or_create(
            project=project,
            name=name,
            defaults={
                'description': description,
                'is_default': is_default,
                'created_by': user
            }
        )
        if created:
            self.stdout.write(f'  Created branch: {name}')
        return branch

    def create_commit(self, project, branch, user, message, description, file_changes):
        """Create a project commit"""
        # Generate commit hash
        hash_input = f"{uuid.uuid4()}{user.id}{message}"
        commit_hash = hashlib.sha1(hash_input.encode()).hexdigest()

        # Calculate statistics
        additions = sum(change.get('additions', 0) for change in file_changes.values())
        deletions = sum(change.get('deletions', 0) for change in file_changes.values())
        files_changed = len(file_changes)

        commit = ProjectCommit.objects.create(
            project=project,
            branch=branch,
            author=user,
            message=message,
            description=description,
            hash=commit_hash,
            file_changes=file_changes,
            additions=additions,
            deletions=deletions,
            files_changed=files_changed
        )

        # Create sample project files if they don't exist
        for file_path, change_data in file_changes.items():
            project_file, created = ProjectFile.objects.get_or_create(
                project=project,
                path=file_path,
                defaults={
                    'name': file_path.split('/')[-1],
                    'file_type': 'file',
                    'content': change_data.get('content', ''),
                    'size': len(change_data.get('content', ''))
                }
            )

            # Create file version
            ProjectFileVersion.objects.create(
                file=project_file,
                commit=commit,
                content=change_data.get('content', ''),
                content_hash=hashlib.sha256(change_data.get('content', '').encode()).hexdigest(),
                size=len(change_data.get('content', '')),
                change_type=change_data.get('change_type', 'modified'),
                lines_added=change_data.get('additions', 0),
                lines_deleted=change_data.get('deletions', 0)
            )

        self.stdout.write(f'  Created commit: {commit.short_hash} - {message}')
        return commit

    def create_tag(self, project, user, commit, name, tag_type, release_notes):
        """Create a project tag"""
        tag = ProjectTag.objects.create(
            project=project,
            commit=commit,
            name=name,
            tag_type=tag_type,
            release_notes=release_notes,
            is_prerelease=tag_type == 'prerelease',
            created_by=user
        )
        self.stdout.write(f'  Created tag: {name}')
        return tag

    def create_pull_request(self, project, user, source_branch, target_branch, title, description):
        """Create a pull request"""
        pr = ProjectPullRequest.objects.create(
            project=project,
            source_branch=source_branch,
            target_branch=target_branch,
            title=title,
            description=description,
            author=user,
            status='open',
            is_mergeable=True,
            has_conflicts=False
        )
        self.stdout.write(f'  Created pull request: {title}')
        return pr 