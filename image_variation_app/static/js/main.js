// Image Variation Generator - Main JavaScript

class ImageVariationApp {
    constructor() {
        this.uploadedFilename = null;
        this.selectedPrompts = [];
        this.isGenerating = false;
    }

    static init() {
        const app = new ImageVariationApp();
        app.bindEvents();
        app.checkAPIStatus();
    }

    bindEvents() {
        // File upload events
        const uploadArea = document.getElementById('upload-area');
        const fileInput = document.getElementById('file-input');

        // Click to upload
        uploadArea.addEventListener('click', () => {
            if (!this.isGenerating) {
                fileInput.click();
            }
        });

        // File input change
        fileInput.addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                this.handleFileUpload(e.target.files[0]);
            }
        });

        // Drag and drop
        uploadArea.addEventListener('dragover', (e) => {
            e.preventDefault();
            uploadArea.classList.add('dragover');
        });

        uploadArea.addEventListener('dragleave', () => {
            uploadArea.classList.remove('dragover');
        });

        uploadArea.addEventListener('drop', (e) => {
            e.preventDefault();
            uploadArea.classList.remove('dragover');
            
            if (e.dataTransfer.files.length > 0 && !this.isGenerating) {
                this.handleFileUpload(e.dataTransfer.files[0]);
            }
        });

        // Change image button
        document.getElementById('change-image')?.addEventListener('click', () => {
            this.resetUpload();
        });

        // Prompt selection events
        this.bindPromptEvents();

        // Generate button
        document.getElementById('generate-btn')?.addEventListener('click', () => {
            this.generateVariations();
        });

        // Auto-generate all button
        document.getElementById('auto-generate-btn')?.addEventListener('click', () => {
            this.autoGenerateAll();
        });

        // Interactive generate button
        document.getElementById('interactive-generate-btn')?.addEventListener('click', () => {
            this.startInteractiveGeneration();
        });

        // Notification close buttons
        document.getElementById('close-error')?.addEventListener('click', () => {
            this.hideNotification('error-message');
        });

        document.getElementById('close-success')?.addEventListener('click', () => {
            this.hideNotification('success-message');
        });
    }

    bindPromptEvents() {
        // Category checkboxes
        document.querySelectorAll('.category-checkbox').forEach(checkbox => {
            checkbox.addEventListener('change', (e) => {
                const category = e.target.dataset.category;
                const categoryDiv = e.target.closest('.prompt-category');
                const promptCheckboxes = categoryDiv.querySelectorAll('.prompt-checkbox');
                
                promptCheckboxes.forEach(cb => {
                    cb.checked = e.target.checked;
                });
                
                this.updateSelectedPrompts();
            });
        });

        // Individual prompt checkboxes
        document.querySelectorAll('.prompt-checkbox').forEach(checkbox => {
            checkbox.addEventListener('change', () => {
                this.updateSelectedPrompts();
                this.updateCategoryCheckboxes();
            });
        });

        // Quick select buttons
        document.getElementById('select-all')?.addEventListener('click', () => {
            document.querySelectorAll('.prompt-checkbox').forEach(cb => cb.checked = true);
            document.querySelectorAll('.category-checkbox').forEach(cb => cb.checked = true);
            this.updateSelectedPrompts();
        });

        document.getElementById('select-none')?.addEventListener('click', () => {
            document.querySelectorAll('.prompt-checkbox').forEach(cb => cb.checked = false);
            document.querySelectorAll('.category-checkbox').forEach(cb => cb.checked = false);
            this.updateSelectedPrompts();
        });

        document.getElementById('select-random')?.addEventListener('click', () => {
            // Clear all selections first
            document.querySelectorAll('.prompt-checkbox').forEach(cb => cb.checked = false);
            
            // Get all prompt checkboxes and select 5 random ones
            const allPrompts = Array.from(document.querySelectorAll('.prompt-checkbox'));
            const randomPrompts = this.getRandomElements(allPrompts, 5);
            
            randomPrompts.forEach(cb => cb.checked = true);
            
            this.updateSelectedPrompts();
            this.updateCategoryCheckboxes();
        });
    }

    updateCategoryCheckboxes() {
        document.querySelectorAll('.category-checkbox').forEach(categoryCheckbox => {
            const category = categoryCheckbox.dataset.category;
            const categoryDiv = categoryCheckbox.closest('.prompt-category');
            const promptCheckboxes = categoryDiv.querySelectorAll('.prompt-checkbox');
            const checkedPrompts = categoryDiv.querySelectorAll('.prompt-checkbox:checked');
            
            if (checkedPrompts.length === 0) {
                categoryCheckbox.checked = false;
                categoryCheckbox.indeterminate = false;
            } else if (checkedPrompts.length === promptCheckboxes.length) {
                categoryCheckbox.checked = true;
                categoryCheckbox.indeterminate = false;
            } else {
                categoryCheckbox.checked = false;
                categoryCheckbox.indeterminate = true;
            }
        });
    }

    updateSelectedPrompts() {
        const checkedBoxes = document.querySelectorAll('.prompt-checkbox:checked');
        this.selectedPrompts = Array.from(checkedBoxes).map(cb => cb.value);
        
        // Update count display
        const countElement = document.getElementById('selected-count');
        if (countElement) {
            countElement.textContent = `${this.selectedPrompts.length} prompts selected`;
        }

        // Enable/disable generate buttons
        const generateBtn = document.getElementById('generate-btn');
        const autoGenerateBtn = document.getElementById('auto-generate-btn');
        const interactiveBtn = document.getElementById('interactive-generate-btn');
        
        if (generateBtn) {
            generateBtn.disabled = this.selectedPrompts.length === 0 || !this.uploadedFilename || this.isGenerating;
        }
        
        if (autoGenerateBtn) {
            autoGenerateBtn.disabled = !this.uploadedFilename || this.isGenerating;
        }
        
        if (interactiveBtn) {
            interactiveBtn.disabled = !this.uploadedFilename || this.isGenerating;
        }
    }

    async handleFileUpload(file) {
        if (!this.isValidFile(file)) {
            this.showNotification('error', 'Please select a valid image file (JPG, PNG, GIF, WebP)');
            return;
        }

        if (file.size > 16 * 1024 * 1024) { // 16MB
            this.showNotification('error', 'File size must be less than 16MB');
            return;
        }

        this.showUploadProgress();

        const formData = new FormData();
        formData.append('file', file);

        try {
            const response = await fetch('/upload', {
                method: 'POST',
                body: formData
            });

            const result = await response.json();

            if (result.success) {
                this.uploadedFilename = result.filename;
                this.showImagePreview(result.filename, result.image_info);
                this.showPromptSection();
                this.showNotification('success', 'Image uploaded successfully!');
            } else {
                this.showNotification('error', result.error || 'Upload failed');
            }
        } catch (error) {
            this.showNotification('error', 'Network error during upload');
        } finally {
            this.hideUploadProgress();
        }
    }

    isValidFile(file) {
        const validTypes = ['image/jpeg', 'image/jpg', 'image/png', 'image/gif', 'image/webp'];
        return validTypes.includes(file.type);
    }

    showUploadProgress() {
        document.getElementById('upload-progress').classList.remove('hidden');
        document.getElementById('progress-bar').style.width = '100%';
    }

    hideUploadProgress() {
        document.getElementById('upload-progress').classList.add('hidden');
        document.getElementById('progress-bar').style.width = '0%';
    }

    showImagePreview(filename, imageInfo) {
        const previewSection = document.getElementById('image-preview');
        const previewImage = document.getElementById('preview-image');
        const imageInfoElement = document.getElementById('image-info');

        previewImage.src = `/uploads/${filename}`;
        
        if (imageInfo) {
            imageInfoElement.innerHTML = `
                <div class="space-y-1">
                    <div><strong>Size:</strong> ${imageInfo.width} × ${imageInfo.height}px</div>
                    <div><strong>Format:</strong> ${imageInfo.format}</div>
                    <div><strong>File size:</strong> ${imageInfo.size_mb}MB</div>
                </div>
            `;
        }

        previewSection.classList.remove('hidden');
        document.getElementById('upload-content').classList.add('hidden');
    }

    showPromptSection() {
        document.getElementById('prompt-section').classList.remove('hidden');
        document.getElementById('generate-section').classList.remove('hidden');
        this.updateSelectedPrompts();
    }

    resetUpload() {
        this.uploadedFilename = null;
        this.selectedPrompts = [];
        
        document.getElementById('image-preview').classList.add('hidden');
        document.getElementById('upload-content').classList.remove('hidden');
        document.getElementById('prompt-section').classList.add('hidden');
        document.getElementById('generate-section').classList.add('hidden');
        document.getElementById('results-section').classList.add('hidden');
        
        // Clear file input
        document.getElementById('file-input').value = '';
        
        // Clear prompt selections
        document.querySelectorAll('.prompt-checkbox').forEach(cb => cb.checked = false);
        document.querySelectorAll('.category-checkbox').forEach(cb => {
            cb.checked = false;
            cb.indeterminate = false;
        });
    }

    async generateVariations() {
        if (!this.uploadedFilename || this.selectedPrompts.length === 0 || this.isGenerating) {
            return;
        }

        this.isGenerating = true;
        this.showGenerationProgress();

        try {
            const response = await fetch('/generate', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    filename: this.uploadedFilename,
                    prompts: this.selectedPrompts
                })
            });

            const result = await response.json();

            if (result.success) {
                this.displayResults(result.results, result.original_filename);
                this.showNotification('success', `Generated ${result.results.length} variations!`);
            } else {
                this.showNotification('error', result.error || 'Generation failed');
            }
        } catch (error) {
            this.showNotification('error', 'Network error during generation');
        } finally {
            this.isGenerating = false;
            this.hideGenerationProgress();
            this.updateSelectedPrompts();
        }
    }

    showGenerationProgress() {
        const progressSection = document.getElementById('generation-progress');
        const generateBtn = document.getElementById('generate-btn');
        
        progressSection.classList.remove('hidden');
        generateBtn.disabled = true;
        generateBtn.innerHTML = '<i class="fas fa-spinner fa-spin mr-2"></i>Generating...';
        
        // Simulate progress
        let progress = 0;
        const progressBar = document.getElementById('generation-bar');
        const progressText = document.getElementById('progress-text');
        const progressCount = document.getElementById('progress-count');
        
        progressCount.textContent = `0 / ${this.selectedPrompts.length}`;
        
        const interval = setInterval(() => {
            progress += Math.random() * 20;
            if (progress > 90) progress = 90;
            progressBar.style.width = `${progress}%`;
        }, 500);

        // Store interval to clear it later
        this.progressInterval = interval;
    }

    hideGenerationProgress() {
        const progressSection = document.getElementById('generation-progress');
        const generateBtn = document.getElementById('generate-btn');
        const autoGenerateBtn = document.getElementById('auto-generate-btn');
        const interactiveBtn = document.getElementById('interactive-generate-btn');
        const progressBar = document.getElementById('generation-bar');
        const progressText = document.getElementById('progress-text');
        
        if (this.progressInterval) {
            clearInterval(this.progressInterval);
        }
        
        progressBar.style.width = '100%';
        
        setTimeout(() => {
            progressSection.classList.add('hidden');
            progressBar.style.width = '0%';
        }, 500);
        
        generateBtn.innerHTML = '<i class="fas fa-magic mr-2"></i>Generate Variations';
        if (autoGenerateBtn) {
            autoGenerateBtn.innerHTML = '<i class="fas fa-rocket mr-2"></i>Auto-Generate All';
        }
        if (interactiveBtn) {
            interactiveBtn.innerHTML = '<i class="fas fa-step-forward mr-2"></i>Interactive Mode';
        }
        
        if (progressText) {
            progressText.textContent = 'Generating image variations...';
        }
    }

    displayResults(results, originalFilename) {
        const resultsSection = document.getElementById('results-section');
        const resultsGrid = document.getElementById('results-grid');
        
        resultsGrid.innerHTML = '';
        
        // Add original image first
        const originalCard = this.createResultCard(
            `/uploads/${originalFilename}`,
            'Original Image',
            'The source image for variations',
            true
        );
        resultsGrid.appendChild(originalCard);
        
        // Add generated variations
        results.forEach((result, index) => {
            const card = this.createResultCard(
                null, // No actual image yet - this is a placeholder
                `Variation ${index + 1}`,
                result.description || result.error || 'Generated variation',
                false,
                result.prompt_used
            );
            resultsGrid.appendChild(card);
        });
        
        resultsSection.classList.remove('hidden');
        
        // Scroll to results
        resultsSection.scrollIntoView({ behavior: 'smooth' });
    }

    createResultCard(imageSrc, title, description, isOriginal = false, prompt = null) {
        const card = document.createElement('div');
        card.className = 'result-card p-4';
        
        const imageHtml = imageSrc 
            ? `<img src="${imageSrc}" alt="${title}" class="w-full h-48 object-cover rounded-lg mb-3">`
            : `<div class="w-full h-48 bg-gray-200 rounded-lg mb-3 flex items-center justify-center">
                 <div class="text-center">
                   <i class="fas fa-image text-3xl text-gray-400 mb-2"></i>
                   <p class="text-sm text-gray-500">Description Generated</p>
                 </div>
               </div>`;
        
        const promptHtml = prompt 
            ? `<div class="mt-2 p-2 bg-purple-50 rounded text-sm">
                 <strong>Prompt:</strong> ${prompt}
               </div>`
            : '';
        
        card.innerHTML = `
            ${imageHtml}
            <h4 class="font-medium text-gray-900 mb-2">${title}</h4>
            <p class="text-sm text-gray-600">${description}</p>
            ${promptHtml}
            ${isOriginal ? '' : `
                <div class="mt-3 pt-3 border-t">
                    <p class="text-xs text-gray-500">
                        <i class="fas fa-info-circle mr-1"></i>
                        Image generation coming soon
                    </p>
                </div>
            `}
        `;
        
        return card;
    }

    showNotification(type, message) {
        const notificationId = `${type}-message`;
        const textId = `${type}-text`;
        
        const notification = document.getElementById(notificationId);
        const textElement = document.getElementById(textId);
        
        if (notification && textElement) {
            textElement.textContent = message;
            notification.classList.remove('hidden');
            
            // Auto-hide after 5 seconds
            setTimeout(() => {
                this.hideNotification(notificationId);
            }, 5000);
        }
    }

    hideNotification(notificationId) {
        const notification = document.getElementById(notificationId);
        if (notification) {
            notification.classList.add('hidden');
        }
    }

    async checkAPIStatus() {
        try {
            const response = await fetch('/test-api');
            const result = await response.json();
            
            if (!result.configured) {
                this.showNotification('error', 'Gemini API not configured. Please add your API key to the .env file.');
            }
        } catch (error) {
            console.log('Could not check API status');
        }
    }

    async autoGenerateAll() {
        if (!this.uploadedFilename || this.isGenerating) {
            return;
        }

        this.isGenerating = true;
        this.showAutoGenerationProgress();

        try {
            const response = await fetch('/generate-all', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    filename: this.uploadedFilename
                })
            });

            const result = await response.json();

            if (result.success) {
                this.trackBatchProgress(result.job_id, result.total_prompts);
                this.showNotification('success', `Auto-generating with ${result.total_prompts} prompts!`);
            } else {
                this.showNotification('error', result.error || 'Auto-generation failed');
                this.isGenerating = false;
                this.hideGenerationProgress();
                this.updateSelectedPrompts();
            }
        } catch (error) {
            this.showNotification('error', 'Network error during auto-generation');
            this.isGenerating = false;
            this.hideGenerationProgress();
            this.updateSelectedPrompts();
        }
    }

    async trackBatchProgress(jobId, totalPrompts) {
        const checkProgress = async () => {
            try {
                const response = await fetch(`/batch-status/${jobId}`);
                const status = await response.json();
                
                if (status.status === 'completed') {
                    this.displayResults(status.results, this.uploadedFilename);
                    this.showNotification('success', `Auto-generated ${status.results.length} variations!`);
                    this.isGenerating = false;
                    this.hideGenerationProgress();
                    this.updateSelectedPrompts();
                } else if (status.status === 'failed') {
                    this.showNotification('error', status.error || 'Auto-generation failed');
                    this.isGenerating = false;
                    this.hideGenerationProgress();
                    this.updateSelectedPrompts();
                } else {
                    // Update progress
                    const progressCount = document.getElementById('progress-count');
                    if (progressCount) {
                        progressCount.textContent = `${status.completed || 0} / ${totalPrompts}`;
                    }
                    
                    const progressBar = document.getElementById('generation-bar');
                    if (progressBar) {
                        const progress = ((status.completed || 0) / totalPrompts) * 100;
                        progressBar.style.width = `${progress}%`;
                    }
                    
                    // Check again in 1 second
                    setTimeout(checkProgress, 1000);
                }
            } catch (error) {
                console.error('Error checking batch progress:', error);
                setTimeout(checkProgress, 2000); // Retry after 2 seconds
            }
        };
        
        checkProgress();
    }

    showAutoGenerationProgress() {
        const progressSection = document.getElementById('generation-progress');
        const generateBtn = document.getElementById('generate-btn');
        const autoGenerateBtn = document.getElementById('auto-generate-btn');
        const progressText = document.getElementById('progress-text');
        
        progressSection.classList.remove('hidden');
        generateBtn.disabled = true;
        autoGenerateBtn.disabled = true;
        autoGenerateBtn.innerHTML = '<i class="fas fa-spinner fa-spin mr-2"></i>Auto-generating...';
        
        if (progressText) {
            progressText.textContent = 'Auto-generating variations with all prompts...';
        }
    }

    getRandomElements(array, count) {
        const shuffled = array.slice();
        for (let i = shuffled.length - 1; i > 0; i--) {
            const j = Math.floor(Math.random() * (i + 1));
            [shuffled[i], shuffled[j]] = [shuffled[j], shuffled[i]];
        }
        return shuffled.slice(0, count);
    }

    async startInteractiveGeneration() {
        if (!this.uploadedFilename || this.isGenerating) {
            return;
        }

        this.isGenerating = true;
        this.currentSessionId = null;

        try {
            const response = await fetch('/generate-interactive', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    filename: this.uploadedFilename
                })
            });

            const result = await response.json();

            if (result.success) {
                this.currentSessionId = result.session_id;
                this.showInteractiveDialog(result);
            } else {
                this.showNotification('error', result.error || 'Failed to start interactive generation');
                this.isGenerating = false;
                this.updateSelectedPrompts();
            }
        } catch (error) {
            this.showNotification('error', 'Network error during interactive generation');
            this.isGenerating = false;
            this.updateSelectedPrompts();
        }
    }

    showInteractiveDialog(sessionData) {
        // Create interactive dialog
        const dialog = document.createElement('div');
        dialog.id = 'interactive-dialog';
        dialog.className = 'fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50';
        
        dialog.innerHTML = `
            <div class="bg-white rounded-lg shadow-xl max-w-2xl w-full mx-4 max-h-[90vh] overflow-hidden">
                <div class="p-6 border-b">
                    <h3 class="text-lg font-semibold text-gray-900">Interactive Generation</h3>
                    <p class="text-sm text-gray-600 mt-1">Generate one prompt at a time and decide whether to continue</p>
                </div>
                
                <div class="p-6 overflow-y-auto" style="max-height: 60vh;">
                    <div class="mb-4">
                        <div class="flex justify-between text-sm text-gray-600 mb-2">
                            <span>Progress: <span id="interactive-progress">1 / ${sessionData.total_prompts}</span></span>
                            <span>Total: ${sessionData.total_prompts} prompts</span>
                        </div>
                        <div class="bg-gray-200 rounded-full h-2">
                            <div id="interactive-progress-bar" class="bg-blue-600 h-2 rounded-full transition-all" style="width: ${(1/sessionData.total_prompts)*100}%"></div>
                        </div>
                    </div>
                    
                    <div class="mb-4 p-4 bg-blue-50 rounded-lg">
                        <h4 class="font-medium text-blue-900 mb-2">Current Prompt (#${sessionData.prompt_number}):</h4>
                        <p class="text-sm text-blue-800" id="current-prompt-text">${sessionData.current_prompt}</p>
                    </div>
                    
                    <div id="current-result" class="hidden mb-4 p-4 bg-green-50 rounded-lg">
                        <h4 class="font-medium text-green-900 mb-2">Generated Description:</h4>
                        <p class="text-sm text-green-800" id="result-description"></p>
                    </div>
                </div>
                
                <div class="p-6 border-t bg-gray-50">
                    <div class="flex justify-between">
                        <button id="stop-interactive" class="px-4 py-2 text-gray-700 bg-gray-200 rounded-md hover:bg-gray-300">
                            Stop & View Results
                        </button>
                        <div class="space-x-2">
                            <button id="generate-current" class="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700">
                                <i class="fas fa-play mr-2"></i>Generate
                            </button>
                            <button id="continue-next" class="hidden px-4 py-2 bg-green-600 text-white rounded-md hover:bg-green-700">
                                <i class="fas fa-arrow-right mr-2"></i>Continue to Next
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        `;
        
        document.body.appendChild(dialog);
        
        // Bind dialog events
        this.bindInteractiveDialogEvents(sessionData);
    }

    bindInteractiveDialogEvents(sessionData) {
        const dialog = document.getElementById('interactive-dialog');
        
        document.getElementById('generate-current').addEventListener('click', () => {
            this.generateCurrentPrompt();
        });
        
        document.getElementById('continue-next').addEventListener('click', () => {
            this.continueToNextPrompt();
        });
        
        document.getElementById('stop-interactive').addEventListener('click', () => {
            this.stopInteractiveGeneration();
        });
    }

    async generateCurrentPrompt() {
        if (!this.currentSessionId) return;
        
        const generateBtn = document.getElementById('generate-current');
        const continueBtn = document.getElementById('continue-next');
        
        generateBtn.disabled = true;
        generateBtn.innerHTML = '<i class="fas fa-spinner fa-spin mr-2"></i>Generating...';
        
        try {
            const response = await fetch(`/generate-next/${this.currentSessionId}`, {
                method: 'POST'
            });
            
            const result = await response.json();
            
            if (result.success) {
                // Show result
                const resultDiv = document.getElementById('current-result');
                const resultDesc = document.getElementById('result-description');
                
                resultDesc.textContent = result.result.description || 'Generation completed';
                resultDiv.classList.remove('hidden');
                
                // Update progress
                const progressText = document.getElementById('interactive-progress');
                const progressBar = document.getElementById('interactive-progress-bar');
                
                progressText.textContent = `${result.completed_count} / ${result.total_prompts}`;
                progressBar.style.width = `${(result.completed_count / result.total_prompts) * 100}%`;
                
                if (result.has_next) {
                    // Show continue button and update prompt
                    continueBtn.classList.remove('hidden');
                    continueBtn.disabled = false;
                    
                    // Store next prompt data
                    this.nextPromptData = result;
                } else {
                    // No more prompts - show completion
                    generateBtn.innerHTML = '<i class="fas fa-check mr-2"></i>Completed!';
                    this.showNotification('success', 'All prompts completed!');
                }
                
                generateBtn.disabled = true;
                
            } else {
                this.showNotification('error', result.error || 'Generation failed');
                generateBtn.innerHTML = '<i class="fas fa-play mr-2"></i>Generate';
                generateBtn.disabled = false;
            }
        } catch (error) {
            this.showNotification('error', 'Network error during generation');
            generateBtn.innerHTML = '<i class="fas fa-play mr-2"></i>Generate';
            generateBtn.disabled = false;
        }
    }

    continueToNextPrompt() {
        if (!this.nextPromptData) return;
        
        // Update UI for next prompt
        const promptText = document.getElementById('current-prompt-text');
        const resultDiv = document.getElementById('current-result');
        const generateBtn = document.getElementById('generate-current');
        const continueBtn = document.getElementById('continue-next');
        
        promptText.textContent = this.nextPromptData.next_prompt;
        resultDiv.classList.add('hidden');
        
        // Update prompt number in title
        const promptTitle = promptText.parentElement.querySelector('h4');
        promptTitle.textContent = `Current Prompt (#${this.nextPromptData.next_prompt_number}):`;
        
        // Reset buttons
        generateBtn.disabled = false;
        generateBtn.innerHTML = '<i class="fas fa-play mr-2"></i>Generate';
        continueBtn.classList.add('hidden');
        
        this.nextPromptData = null;
    }

    async stopInteractiveGeneration() {
        if (!this.currentSessionId) return;
        
        try {
            const response = await fetch(`/interactive-stop/${this.currentSessionId}`, {
                method: 'POST'
            });
            
            const result = await response.json();
            
            if (result.success) {
                // Close dialog
                const dialog = document.getElementById('interactive-dialog');
                if (dialog) {
                    dialog.remove();
                }
                
                // Show results
                if (result.results && result.results.length > 0) {
                    this.displayInteractiveResults(result.results);
                    this.showNotification('success', `Interactive generation completed! Generated ${result.total_results} variations.`);
                } else {
                    this.showNotification('info', 'Interactive generation stopped. No results generated.');
                }
                
                this.isGenerating = false;
                this.currentSessionId = null;
                this.updateSelectedPrompts();
            }
        } catch (error) {
            this.showNotification('error', 'Error stopping interactive generation');
        }
    }

    displayInteractiveResults(results) {
        const resultsSection = document.getElementById('results-section');
        const resultsGrid = document.getElementById('results-grid');
        
        resultsGrid.innerHTML = '';
        
        // Add original image first
        const originalCard = this.createResultCard(
            `/uploads/${this.uploadedFilename}`,
            'Original Image',
            'The source image for variations',
            true
        );
        resultsGrid.appendChild(originalCard);
        
        // Add interactive results
        results.forEach((result, index) => {
            const card = this.createResultCard(
                null,
                `Prompt ${result.prompt_number}`,
                result.description || result.error || 'Generated variation',
                false,
                result.prompt_used
            );
            resultsGrid.appendChild(card);
        });
        
        resultsSection.classList.remove('hidden');
        resultsSection.scrollIntoView({ behavior: 'smooth' });
    }
}

// Export for global use
window.ImageVariationApp = ImageVariationApp;