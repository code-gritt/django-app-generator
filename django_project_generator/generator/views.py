from django.shortcuts import render, HttpResponse
from django import forms
import subprocess
import os
import zipfile
from pathlib import Path
import shutil
import logging

# Set up logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

class ProjectForm(forms.Form):
    project_name = forms.CharField(max_length=100, help_text="Enter the name of your Django project")
    app_name = forms.CharField(max_length=100, help_text="Enter the name of the initial app")

def index(request):
    form = ProjectForm()
    return render(request, 'generator/index.html', {'form': form})

def generate_project(request):
    if request.method == 'POST':
        form = ProjectForm(request.POST)
        if form.is_valid():
            project_name = form.cleaned_data['project_name']
            app_name = form.cleaned_data['app_name']
            base_dir = Path.cwd().parent  # Project root (django_project_generator/)
            output_dir = base_dir / 'generated_projects' / project_name

            try:
                # Ensure output directory is clean
                if output_dir.exists():
                    shutil.rmtree(output_dir)
                os.makedirs(output_dir, exist_ok=True)
                logger.debug(f"Created output directory: {output_dir}")

                # Run django-admin startproject
                result = subprocess.run(
                    ['django-admin', 'startproject', project_name, str(output_dir)],
                    capture_output=True, text=True, check=True
                )
                logger.debug(f"startproject output: {result.stdout}")

                # Change to project directory and create app
                project_dir = output_dir / project_name
                if not project_dir.exists():
                    logger.error(f"Project directory {project_dir} does not exist")
                    return HttpResponse("Error: Project directory was not created.", status=500)
                
                os.chdir(project_dir)
                result = subprocess.run(
                    ['django-admin', 'startapp', app_name],
                    capture_output=True, text=True, check=True
                )
                logger.debug(f"startapp output: {result.stdout}")

                # Create a zip file
                zip_path = base_dir / 'generated_projects' / f'{project_name}.zip'
                with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                    for root, _, files in os.walk(output_dir):
                        for file in files:
                            file_path = Path(root) / file
                            arcname = file_path.relative_to(base_dir / 'generated_projects')
                            zipf.write(file_path, arcname)
                            logger.debug(f"Added {file_path} to ZIP as {arcname}")

                # Serve the zip file
                with open(zip_path, 'rb') as f:
                    response = HttpResponse(f.read(), content_type='application/zip')
                    response['Content-Disposition'] = f'attachment; filename={project_name}.zip'
                    return response

            except subprocess.CalledProcessError as e:
                logger.error(f"Subprocess error: {e.stderr}")
                return HttpResponse(f"Error generating project: {e.stderr}", status=500)
            except Exception as e:
                logger.error(f"Unexpected error: {str(e)}")
                return HttpResponse(f"Unexpected error: {str(e)}", status=500)
            finally:
                # Clean up
                os.chdir(base_dir)  # Return to project root
                if output_dir.exists():
                    shutil.rmtree(output_dir, ignore_errors=True)
                    logger.debug(f"Cleaned up {output_dir}")
                if zip_path.exists():
                    os.remove(zip_path)
                    logger.debug(f"Removed {zip_path}")

    return render(request, 'generator/index.html', {'form': ProjectForm()})