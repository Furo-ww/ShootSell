"""
Local AI Engine for Desktop Application
Optimized for offline processing with GPU acceleration
"""

import torch
import cv2
import numpy as np
from PIL import Image
import time
import json
from typing import List, Dict, Optional
from pathlib import Path
import threading
from queue import Queue

# Import original modules
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from modules.segmentation import SegmentationModule
from modules.attribute_analyzer import AttributeAnalyzer
from modules.image_generator import ImageGenerator
from modules.quality_controller import QualityController
from modules.enhancement_engine import EnhancementEngine

class LocalAIEngine:
    """Local AI processing engine with GPU acceleration"""
    
    def __init__(self):
        self.device = self._detect_device()
        self.models = {}
        self.processing_queue = Queue()
        self.cache = {}
        
        # Initialize modules
        self.segmentation = SegmentationModule()
        self.attribute_analyzer = AttributeAnalyzer()
        self.image_generator = ImageGenerator()
        self.quality_controller = QualityController()
        self.enhancement_engine = EnhancementEngine()
        
        # Performance tracking
        self.processing_times = []
        self.cache_hits = 0
        self.cache_misses = 0
        
        # Load models
        self._load_models()
        
    def _detect_device(self) -> str:
        """Detect available compute device"""
        if torch.cuda.is_available():
            return "cuda"
        elif torch.backends.mps.is_available():
            return "mps"
        else:
            return "cpu"
    
    def _load_models(self):
        """Load AI models with device optimization"""
        print(f"Loading models on {self.device}...")
        
        # Load segmentation models
        self.models['rembg'] = self.segmentation.load_remgb_model(self.device)
        self.models['sam'] = self.segmentation.load_sam_model(self.device)
        
        # Load attribute analysis models
        self.models['clip'] = self.attribute_analyzer.load_clip_model(self.device)
        self.models['attribute_classifier'] = self.attribute_analyzer.load_attribute_model(self.device)
        
        # Load image generation models
        self.models['stable_diffusion'] = self.image_generator.load_stable_diffusion(self.device)
        
        # Load quality control models
        self.models['quality_assessor'] = self.quality_controller.load_quality_model(self.device)
        
        print("All models loaded successfully!")
    
    def generate_enhanced(
        self,
        image_paths: List[str],
        description: str,
        style_preset: str = "professional",
        quality_boost: bool = True,
        hdr_effect: bool = False,
        defect_removal: bool = True
    ) -> Dict:
        """
        Enhanced generation with local processing
        """
        start_time = time.time()
        
        try:
            # Step 1: Load and preprocess images
            images = self._load_images(image_paths)
            
            # Step 2: Segmentation with caching
            masks = self._segment_images(images, image_paths)
            
            # Step 3: Attribute Analysis
            attributes = self._analyze_attributes(images, description, masks)
            
            # Step 4: Image Generation
            generated_images = self._generate_images(
                images, masks, attributes, style_preset
            )
            
            # Step 5: Enhancement Processing
            if quality_boost or hdr_effect or defect_removal:
                generated_images = self._apply_enhancements(
                    generated_images, attributes, quality_boost, hdr_effect, defect_removal
                )
            
            # Step 6: Quality Assessment
            quality_metrics = self._assess_quality(generated_images, attributes)
            
            # Step 7: Final post-processing
            final_images = self._post_process(generated_images, quality_metrics)
            
            processing_time = time.time() - start_time
            
            return {
                'cutout_images': final_images['cutouts'],
                'contextual_images': final_images['contextual'],
                'attributes': attributes,
                'quality_metrics': quality_metrics,
                'processing_time': processing_time,
                'device_used': self.device,
                'cache_stats': {
                    'hits': self.cache_hits,
                    'misses': self.cache_misses
                }
            }
            
        except Exception as e:
            print(f"Generation failed: {e}")
            raise e
    
    def _load_images(self, image_paths: List[str]) -> List[np.ndarray]:
        """Load and preprocess images"""
        images = []
        
        for path in image_paths:
            # Load image
            image = cv2.imread(path)
            if image is None:
                raise ValueError(f"Could not load image: {path}")
            
            # Preprocess
            image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            
            # Resize if too large (for performance)
            max_size = 1024
            h, w = image.shape[:2]
            if max(h, w) > max_size:
                scale = max_size / max(h, w)
                image = cv2.resize(image, (int(w * scale), int(h * scale)))
            
            images.append(image)
        
        return images
    
    def _segment_images(self, images: List[np.ndarray], image_paths: List[str]) -> List[np.ndarray]:
        """Segment images with caching"""
        masks = []
        
        for i, (image, path) in enumerate(zip(images, image_paths)):
            # Check cache first
            cache_key = f"segment_{Path(path).stem}_{hash(image.tobytes())}"
            
            if cache_key in self.cache:
                mask = self.cache[cache_key]
                self.cache_hits += 1
            else:
                # Perform segmentation
                mask = self.segmentation.segment_with_multiple_models(
                    image, self.models
                )
                
                # Cache result
                self.cache[cache_key] = mask
                self.cache_misses += 1
            
            masks.append(mask)
        
        return masks
    
    def _analyze_attributes(
        self, 
        images: List[np.ndarray], 
        description: str,
        masks: List[np.ndarray]
    ) -> Dict:
        """Analyze jewelry attributes"""
        all_attributes = []
        
        for i, (image, mask) in enumerate(zip(images, masks)):
            # Visual analysis
            visual_attrs = self.attribute_analyzer.analyze_visual(
                image, mask, self.models
            )
            
            # Text analysis
            text_attrs = self.attribute_analyzer.analyze_text(description)
            
            # Combine attributes
            combined_attrs = self._combine_attributes(visual_attrs, text_attrs)
            all_attributes.append(combined_attrs)
        
        return {
            'individual': all_attributes,
            'consensus': self._find_consensus(all_attributes)
        }
    
    def _generate_images(
        self,
        images: List[np.ndarray],
        masks: List[np.ndarray],
        attributes: Dict,
        style_preset: str
    ) -> Dict:
        """Generate cutout and contextual images"""
        generated = {'cutouts': [], 'contextual': []}
        
        for i, (image, mask) in enumerate(zip(images, masks)):
            attrs = attributes['individual'][i]
            
            # Generate cutouts
            cutouts = self.image_generator.generate_cutouts(
                image, mask, attrs, self.models
            )
            generated['cutouts'].extend(cutouts)
            
            # Generate contextual images
            contexts = self.image_generator.generate_contextual(
                image, mask, attrs, style_preset, self.models
            )
            generated['contextual'].extend(contexts)
        
        return generated
    
    def _apply_enhancements(
        self,
        images: Dict,
        attributes: Dict,
        quality_boost: bool,
        hdr_effect: bool,
        defect_removal: bool
    ) -> Dict:
        """Apply various enhancements"""
        enhanced = {'cutouts': [], 'contextual': []}
        
        for category in ['cutouts', 'contextual']:
            for img in images[category]:
                enhanced_img = img.copy()
                
                # Quality boost
                if quality_boost:
                    enhanced_img = self.enhancement_engine.quality_boost(enhanced_img)
                
                # HDR effect
                if hdr_effect:
                    enhanced_img = self.enhancement_engine.apply_hdr(enhanced_img)
                
                # Defect removal
                if defect_removal:
                    enhanced_img = self.enhancement_engine.remove_defects(enhanced_img)
                
                enhanced[category].append(enhanced_img)
        
        return enhanced
    
    def _assess_quality(
        self, 
        images: Dict, 
        attributes: Dict
    ) -> Dict:
        """Assess quality of generated images"""
        quality_metrics = {}
        
        for category in ['cutouts', 'contextual']:
            for i, img in enumerate(images[category]):
                # Multiple quality assessments
                clip_score = self.quality_controller.assess_clip_similarity(
                    img, attributes['consensus'], self.models
                )
                
                geometry_score = self.quality_controller.assess_geometry(img)
                realism_score = self.quality_controller.assess_realism(img)
                
                # Overall score
                overall = (clip_score + geometry_score + realism_score) / 3
                
                quality_metrics[f"{category}_{i}"] = {
                    'clip_score': clip_score,
                    'geometry_score': geometry_score,
                    'realism_score': realism_score,
                    'overall_score': overall
                }
        
        return quality_metrics
    
    def _post_process(
        self, 
        images: Dict, 
        quality_metrics: Dict
    ) -> Dict:
        """Final post-processing"""
        final = {'cutouts': [], 'contextual': []}
        
        for category in ['cutouts', 'contextual']:
            for i, img in enumerate(images[category]):
                metrics = quality_metrics.get(f"{category}_{i}", {})
                
                # Only include high-quality images
                if metrics.get('overall_score', 0) >= 0.75:
                    final_img = self._final_enhance(img, metrics)
                    final[category].append(final_img)
        
        return final
    
    def _final_enhance(self, image: np.ndarray, metrics: Dict) -> np.ndarray:
        """Final enhancement based on quality metrics"""
        enhanced = image.copy()
        
        # Adjust based on metrics
        if metrics.get('clip_score', 0) < 0.85:
            # Boost contrast and sharpness
            enhanced = cv2.convertScaleAbs(enhanced, alpha=1.1, beta=10)
            enhanced = cv2.filter2D(enhanced, -1, np.array([[-1,-1,-1], [-1,9,-1], [-1,-1,-1]]))
        
        return enhanced
    
    def _combine_attributes(self, visual: Dict, text: Dict) -> Dict:
        """Combine visual and text attributes"""
        combined = visual.copy()
        
        # Text takes precedence for specified attributes
        text_priority = ['material', 'category', 'style']
        for key in text_priority:
            if key in text:
                combined[key] = text[key]
        
        return combined
    
    def _find_consensus(self, all_attributes: List[Dict]) -> Dict:
        """Find consensus attributes from multiple images"""
        consensus = {}
        
        # Collect all keys
        all_keys = set()
        for attrs in all_attributes:
            all_keys.update(attrs.keys())
        
        # Find most common value for each key
        for key in all_keys:
            values = [attrs.get(key) for attrs in all_attributes if attrs.get(key)]
            if values:
                from collections import Counter
                consensus[key] = Counter(values).most_common(1)[0][0]
        
        return consensus
    
    def get_processing_stats(self) -> Dict:
        """Get processing statistics"""
        avg_time = np.mean(self.processing_times) if self.processing_times else 0
        cache_hit_rate = self.cache_hits / (self.cache_hits + self.cache_misses) if (self.cache_hits + self.cache_misses) > 0 else 0
        
        return {
            'device': self.device,
            'average_processing_time': avg_time,
            'cache_hit_rate': cache_hit_rate,
            'total_processed': len(self.processing_times),
            'models_loaded': len(self.models)
        }
    
    def clear_cache(self):
        """Clear processing cache"""
        self.cache.clear()
        self.cache_hits = 0
        self.cache_misses = 0
    
    def preload_models(self):
        """Preload all models for faster processing"""
        for model_name in self.models:
            if hasattr(self.models[model_name], 'eval'):
                self.models[model_name].eval()
                if self.device != 'cpu':
                    self.models[model_name].to(self.device)
    
    def health_check(self) -> Dict:
        """Check health of AI engine"""
        return {
            'status': 'healthy',
            'device': self.device,
            'models_loaded': len(self.models),
            'memory_usage': torch.cuda.memory_allocated() if self.device == 'cuda' else 0,
            'cache_size': len(self.cache)
        }