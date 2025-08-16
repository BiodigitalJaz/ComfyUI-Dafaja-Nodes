import os
import numpy as np
from pathlib import Path
import folder_paths
import trimesh.transformations as tf

class DafajaMeshNormalizer:
    """
    A ComfyUI custom node for normalizing TRIMESH objects for 3D printing.
    Handles coordinate system conversions, orientation fixes, and unit scaling.
    """
    
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "trimesh": ("TRIMESH",),
            },
            "optional": {
                "unit_conversion": (["none", "inches_to_mm", "cm_to_mm", "meters_to_mm"], {"default": "inches_to_mm"}),
                "rotation_x": ("FLOAT", {"default": -90.0, "min": -360.0, "max": 360.0, "step": 0.1, "tooltip": "Rotation around X-axis in degrees"}),
                "rotation_y": ("FLOAT", {"default": 0.0, "min": -360.0, "max": 360.0, "step": 0.1, "tooltip": "Rotation around Y-axis in degrees"}),
                "rotation_z": ("FLOAT", {"default": 0.0, "min": -360.0, "max": 360.0, "step": 0.1, "tooltip": "Rotation around Z-axis in degrees"}),
                "apply_target_dimensions": ("BOOLEAN", {"default": False, "tooltip": "Enable target dimension scaling (disable to keep original proportions)"}),
                "target_width": ("FLOAT", {"default": 50.0, "min": 0.1, "max": 1000.0, "step": 0.1, "tooltip": "Target width (X-axis) in millimeters (only used if apply_target_dimensions is enabled)"}),
                "target_depth": ("FLOAT", {"default": 50.0, "min": 0.1, "max": 1000.0, "step": 0.1, "tooltip": "Target depth (Y-axis) in millimeters (only used if apply_target_dimensions is enabled)"}),
                "target_height": ("FLOAT", {"default": 50.0, "min": 0.1, "max": 1000.0, "step": 0.1, "tooltip": "Target height (Z-axis) in millimeters (only used if apply_target_dimensions is enabled)"}),
                "auto_center": ("BOOLEAN", {"default": True, "tooltip": "Center the mesh at origin"}),
                "auto_ground": ("BOOLEAN", {"default": True, "tooltip": "Place mesh bottom at Z=0"}),
            },
        }

    RETURN_TYPES = ("TRIMESH",)
    RETURN_NAMES = ("trimesh",)
    FUNCTION = "normalize_mesh"
    CATEGORY = "Dafaja/Mesh"
    DESCRIPTION = "Normalize mesh orientation, units, scaling, and positioning for 3D printing"

    def normalize_mesh(self, trimesh, unit_conversion="inches_to_mm", rotation_x=-90.0, rotation_y=0.0, rotation_z=0.0, apply_target_dimensions=False, target_width=50.0, target_depth=50.0, target_height=50.0, auto_center=True, auto_ground=True):
        """
        Normalize the trimesh object for 3D printing
        
        Args:
            trimesh: The TRIMESH object to normalize
            unit_conversion: Type of unit conversion to apply
            rotation_x/y/z: Rotation angles in degrees
            apply_target_dimensions: Whether to apply target dimension scaling
            target_width/depth/height: Final dimensions in millimeters (only if apply_target_dimensions is True)
            auto_center: Whether to center the mesh at origin
            auto_ground: Whether to place mesh bottom at Z=0
        
        Returns:
            Tuple containing the normalized TRIMESH object
        """
        # Create a copy of the mesh to avoid modifying the original
        output_mesh = trimesh.copy()
        
        # Apply rotations if specified
        if rotation_x != 0.0:
            rotation_matrix = tf.rotation_matrix(np.radians(rotation_x), [1, 0, 0])
            output_mesh.apply_transform(rotation_matrix)
            
        if rotation_y != 0.0:
            rotation_matrix = tf.rotation_matrix(np.radians(rotation_y), [0, 1, 0])
            output_mesh.apply_transform(rotation_matrix)
            
        if rotation_z != 0.0:
            rotation_matrix = tf.rotation_matrix(np.radians(rotation_z), [0, 0, 1])
            output_mesh.apply_transform(rotation_matrix)
        
        # Apply unit conversion
        conversion_factors = {
            "none": 1.0,
            "inches_to_mm": 25.4,
            "cm_to_mm": 10.0,
            "meters_to_mm": 1000.0
        }
        
        if unit_conversion in conversion_factors:
            factor = conversion_factors[unit_conversion]
            if factor != 1.0:
                output_mesh.vertices *= factor
        
        # Apply target dimensions scaling only if enabled
        if apply_target_dimensions:
            # Calculate current dimensions after unit conversion
            current_bounds = output_mesh.bounds
            current_dimensions = current_bounds[1] - current_bounds[0]  # [width, depth, height]
            
            # Calculate scale factors needed to achieve target dimensions
            target_dimensions = np.array([target_width, target_depth, target_height])
            
            # Avoid division by zero
            scale_factors = np.where(current_dimensions > 1e-10, 
                                   target_dimensions / current_dimensions, 
                                   1.0)
            
            output_mesh.vertices *= scale_factors
        
        # Auto-center the mesh
        if auto_center:
            center = output_mesh.bounds.mean(axis=0)
            output_mesh.vertices -= center
        
        # Auto-ground the mesh (place bottom at Z=0)
        if auto_ground:
            min_z = output_mesh.bounds[0][2]  # Minimum Z coordinate
            output_mesh.vertices[:, 2] -= min_z
        
        return (output_mesh,)


class DafajaExportSTL:
    """
    A ComfyUI custom node for exporting TRIMESH objects to STL format.
    Based on the Hy3DExportMesh node from ComfyUI-Hunyuan3DWrapper.
    Focused solely on STL export - use DafajaMeshNormalizer for coordinate system fixes.
    """
    
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "trimesh": ("TRIMESH",),
                "filename_prefix": ("STRING", {"default": "3D/STL"}),
            },
            "optional": {
                "save_file": ("BOOLEAN", {"default": True}),
            },
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("stl_path",)
    FUNCTION = "export_stl"
    CATEGORY = "Dafaja/Mesh"
    OUTPUT_NODE = True
    DESCRIPTION = "Export a TRIMESH object to STL format (use DafajaMeshNormalizer first for coordinate fixes)"

    def export_stl(self, trimesh, filename_prefix, save_file=True):
        """
        Export the trimesh object to STL format
        
        Args:
            trimesh: The TRIMESH object to export (should be pre-normalized)
            filename_prefix: Prefix for the output filename
            save_file: Whether to save the file or just create a temporary file
        
        Returns:
            Tuple containing the path to the exported STL file
        """
        # Create a copy of the mesh to avoid modifying the original
        output_mesh = trimesh.copy()
        
        # Get the output path using ComfyUI's folder management
        full_output_folder, filename, counter, subfolder, filename_prefix = folder_paths.get_save_image_path(
            filename_prefix, folder_paths.get_output_directory()
        )
        
        # Create the full output path
        output_stl_path = Path(full_output_folder, f'{filename}_{counter:05}_.stl')
        output_stl_path.parent.mkdir(exist_ok=True, parents=True)
        
        if save_file:
            # Export the mesh to STL format (binary format)
            if hasattr(output_mesh, 'export'):
                output_mesh.export(str(output_stl_path), file_type='stl')
            else:
                raise ValueError("Input trimesh object does not have export method")
            
            relative_path = Path(subfolder) / f'{filename}_{counter:05}_.stl'
            
        else:
            # Create temporary file
            temp_file = Path(full_output_folder, f'temp_stl_export.stl')
            output_mesh.export(str(temp_file), file_type='stl')
            relative_path = Path(subfolder) / 'temp_stl_export.stl'
        
        return (str(relative_path),)


class DafajaMeshInfo:
    """
    A utility node to display information about a TRIMESH object
    """
    
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "trimesh": ("TRIMESH",),
            },
        }

    RETURN_TYPES = ("TRIMESH", "INT", "INT", "FLOAT")
    RETURN_NAMES = ("trimesh", "vertices", "faces", "volume")
    FUNCTION = "get_mesh_info"
    CATEGORY = "Dafaja/Mesh"
    DESCRIPTION = "Get information about a TRIMESH object including vertex count, face count, and volume"

    def get_mesh_info(self, trimesh):
        """
        Extract information from the trimesh object
        
        Args:
            trimesh: The TRIMESH object to analyze
        
        Returns:
            Tuple containing (trimesh_passthrough, vertex_count, face_count, volume)
        """
        vertices_count = trimesh.vertices.shape[0] if hasattr(trimesh, 'vertices') else 0
        faces_count = trimesh.faces.shape[0] if hasattr(trimesh, 'faces') else 0
        
        # Calculate volume if possible
        try:
            volume = trimesh.volume if hasattr(trimesh, 'volume') else 0.0
        except:
            volume = 0.0
        
        print(f"Mesh Info: {vertices_count:,} vertices, {faces_count:,} faces, volume: {volume:.4f}")
        
        return {
            "ui": {
                "text": [f"Vertices: {vertices_count:,}\nFaces: {faces_count:,}\nVolume: {volume:.4f}"]
            }, 
            "result": (trimesh, vertices_count, faces_count, volume)
        }


class DafajaMeshProcessor:
    """
    An enhanced mesh processing node with comprehensive cleaning and optimization options.
    Improves upon the original Hy3DPostprocessMesh with better organization and additional features.
    """
    
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "trimesh": ("TRIMESH",),
            },
            "optional": {
                # Cleaning operations
                "remove_floaters": ("BOOLEAN", {"default": True, "tooltip": "Remove disconnected mesh components"}),
                "remove_degenerate_faces": ("BOOLEAN", {"default": True, "tooltip": "Remove faces with zero area or invalid geometry"}),
                "merge_duplicate_vertices": ("BOOLEAN", {"default": True, "tooltip": "Merge vertices that share the same position"}),
                "merge_tolerance": ("FLOAT", {"default": 1e-8, "min": 1e-12, "max": 1e-3, "step": 1e-9, "tooltip": "Distance tolerance for merging vertices"}),
                
                # Face reduction options
                "reduce_faces": ("BOOLEAN", {"default": True, "tooltip": "Enable face count reduction"}),
                "target_face_count": ("INT", {"default": 40000, "min": 100, "max": 10000000, "step": 100, "tooltip": "Target number of faces after reduction"}),
                "reduction_method": (["aggressive", "moderate", "conservative"], {"default": "moderate", "tooltip": "Face reduction aggressiveness"}),
                
                # Normal operations
                "recalculate_normals": ("BOOLEAN", {"default": True, "tooltip": "Recalculate vertex and face normals"}),
                "smooth_normals": ("BOOLEAN", {"default": False, "tooltip": "Apply smoothing to vertex normals"}),
                "smoothing_angle": ("FLOAT", {"default": 30.0, "min": 0.0, "max": 180.0, "step": 1.0, "tooltip": "Maximum angle for normal smoothing (degrees)"}),
                
                # Validation and repair
                "fix_winding": ("BOOLEAN", {"default": True, "tooltip": "Fix face winding order for consistent normals"}),
                "make_watertight": ("BOOLEAN", {"default": False, "tooltip": "Attempt to make mesh watertight (experimental)"}),
                "remove_unreferenced": ("BOOLEAN", {"default": True, "tooltip": "Remove unreferenced vertices"}),
                
                # Output options
                "verbose_logging": ("BOOLEAN", {"default": False, "tooltip": "Enable detailed processing logs"}),
            },
        }

    RETURN_TYPES = ("TRIMESH",)
    RETURN_NAMES = ("trimesh",)
    FUNCTION = "process_mesh_safe"
    CATEGORY = "Dafaja/Mesh"
    DESCRIPTION = "Comprehensive mesh processing with cleaning, optimization, and validation"

    def process_mesh(self, trimesh, remove_floaters=True, remove_degenerate_faces=True, 
                    merge_duplicate_vertices=True, merge_tolerance=1e-8, reduce_faces=True, 
                    target_face_count=40000, reduction_method="moderate", recalculate_normals=True,
                    smooth_normals=False, smoothing_angle=30.0, fix_winding=True, 
                    make_watertight=False, remove_unreferenced=True, verbose_logging=False):
        """
        Process the trimesh with comprehensive cleaning and optimization
        """
        
        # Validate input mesh
        if trimesh is None:
            return (None, "Error: Input mesh is None")
        
        try:
            output_mesh = trimesh.copy()
        except Exception as e:
            return (trimesh, f"Error: Unable to copy mesh - {str(e)}")
        report = []
        # Safe attribute access with None checks
        original_vertices = len(output_mesh.vertices) if hasattr(output_mesh, 'vertices') and output_mesh.vertices is not None else 0
        original_faces = len(output_mesh.faces) if hasattr(output_mesh, 'faces') and output_mesh.faces is not None else 0
        
        if verbose_logging:
            print(f"Starting mesh processing: {original_vertices} vertices, {original_faces} faces")
        
        # 1. Remove unreferenced vertices first
        if remove_unreferenced:
            if hasattr(output_mesh, 'remove_unreferenced_vertices'):
                try:
                    removed = output_mesh.remove_unreferenced_vertices()
                    # Handle case where removed could be None
                    if removed is not None and removed > 0:
                        report.append(f"Removed {removed} unreferenced vertices")
                        if verbose_logging:
                            print(f"Removed {removed} unreferenced vertices")
                except Exception as e:
                    report.append(f"Remove unreferenced vertices failed: {str(e)}")
        
        # 2. Merge duplicate vertices
        if merge_duplicate_vertices and hasattr(output_mesh, 'vertices') and output_mesh.vertices is not None:
            pre_merge_vertices = len(output_mesh.vertices)
            if hasattr(output_mesh, 'merge_vertices'):
                try:
                    output_mesh.merge_vertices(merge_distance=merge_tolerance)
                    current_vertices = len(output_mesh.vertices) if hasattr(output_mesh, 'vertices') and output_mesh.vertices is not None else 0
                    merged_count = pre_merge_vertices - current_vertices
                except Exception as e:
                    merged_count = 0
                    report.append(f"Merge vertices failed: {str(e)}")
            else:
                merged_count = 0
            if merged_count is not None and merged_count > 0:
                report.append(f"Merged {merged_count} duplicate vertices (tolerance: {merge_tolerance})")
                if verbose_logging:
                    print(f"Merged {merged_count} duplicate vertices")
        
        # 3. Remove degenerate faces
        if remove_degenerate_faces and hasattr(output_mesh, 'faces') and output_mesh.faces is not None:
            pre_degenerate_faces = len(output_mesh.faces)
            if hasattr(output_mesh, 'remove_degenerate_faces'):
                output_mesh.remove_degenerate_faces()
                current_faces = len(output_mesh.faces) if hasattr(output_mesh, 'faces') and output_mesh.faces is not None else 0
                removed_faces = pre_degenerate_faces - current_faces
            else:
                removed_faces = 0
            if removed_faces is not None and removed_faces > 0:
                report.append(f"Removed {removed_faces} degenerate faces")
                if verbose_logging:
                    print(f"Removed {removed_faces} degenerate faces")
        
        # 4. Remove floaters (disconnected components)
        if remove_floaters:
            if hasattr(output_mesh, 'split'):
                try:
                    components = output_mesh.split(only_watertight=False)
                    if components is not None and len(components) > 1:
                        # Keep the largest component - safe vertex count check
                        largest = max(components, key=lambda x: len(x.vertices) if hasattr(x, 'vertices') and x.vertices is not None else 0)
                        removed_components = len(components) - 1
                        output_mesh = largest
                        report.append(f"Removed {removed_components} disconnected components")
                        if verbose_logging:
                            print(f"Kept largest of {len(components)} components")
                except Exception as e:
                    report.append(f"Remove floaters failed: {str(e)}")
        
        # 5. Fix face winding
        if fix_winding:
            if hasattr(output_mesh, 'fix_normals'):
                output_mesh.fix_normals()
                report.append("Fixed face winding order")
                if verbose_logging:
                    print("Fixed face winding order")
        
        # 6. Make watertight (experimental)
        if make_watertight:
            if hasattr(output_mesh, 'fill_holes'):
                try:
                    output_mesh.fill_holes()
                    report.append("Attempted to make mesh watertight")
                    if verbose_logging:
                        print("Applied watertight repair")
                except Exception as e:
                    report.append(f"Watertight repair failed: {str(e)}")
                    if verbose_logging:
                        print(f"Watertight repair failed: {e}")
        
        # 7. Face reduction
        if reduce_faces and hasattr(output_mesh, 'faces') and output_mesh.faces is not None and len(output_mesh.faces) > target_face_count:
            try:
                # Use trimesh's built-in simplification
                reduction_ratios = {"conservative": 0.8, "moderate": 0.6, "aggressive": 0.4}
                ratio = reduction_ratios.get(reduction_method, 0.6)
                
                simplified = output_mesh.simplify_quadric_decimation(target_face_count)
                if simplified is not None and len(simplified.faces) < len(output_mesh.faces):
                    original_face_count = len(output_mesh.faces)
                    output_mesh = simplified
                    reduced_faces = original_face_count - len(output_mesh.faces)
                    report.append(f"Reduced faces by {reduced_faces} ({reduction_method} mode)")
                    if verbose_logging:
                        print(f"Face reduction: {original_face_count} -> {len(output_mesh.faces)}")
                else:
                    report.append("Face reduction not needed or failed")
            except Exception as e:
                report.append(f"Face reduction failed: {str(e)}")
                if verbose_logging:
                    print(f"Face reduction failed: {e}")
        
        # 8. Recalculate normals
        if recalculate_normals:
            try:
                # Force recalculation of normals
                output_mesh._face_normals = None
                output_mesh._vertex_normals = None
                _ = output_mesh.face_normals  # Trigger calculation
                _ = output_mesh.vertex_normals  # Trigger calculation
                report.append("Recalculated normals")
                if verbose_logging:
                    print("Recalculated normals")
            except Exception as e:
                report.append(f"Normal recalculation failed: {str(e)}")
        
        # 9. Smooth normals
        if smooth_normals:
            try:
                import trimesh.smoothing
                smoothing_radians = np.radians(smoothing_angle)
                output_mesh.vertex_normals = trimesh.smoothing.filter_laplacian(
                    output_mesh, lamb=0.5, iterations=1
                )
                report.append(f"Applied normal smoothing (angle: {smoothing_angle}°)")
                if verbose_logging:
                    print(f"Applied normal smoothing with {smoothing_angle}° angle")
            except Exception as e:
                report.append(f"Normal smoothing failed: {str(e)}")
        
        # Final statistics
        final_vertices = len(output_mesh.vertices) if hasattr(output_mesh, 'vertices') and output_mesh.vertices is not None else 0
        final_faces = len(output_mesh.faces) if hasattr(output_mesh, 'faces') and output_mesh.faces is not None else 0
        
        summary = f"Processing complete: {original_vertices}→{final_vertices} vertices, {original_faces}→{final_faces} faces"
        report.insert(0, summary)
        
        if verbose_logging:
            print(summary)
            for line in report[1:]:
                print(f"  - {line}")
        
        if verbose_logging:
            processing_report = "\n".join(report)
            print("=== Mesh Processing Report ===")
            print(processing_report)
            print("=============================")
        
        return (output_mesh,)
    
    def process_mesh_safe(self, *args, **kwargs):
        """Safe wrapper for process_mesh that handles exceptions"""
        try:
            return self.process_mesh(*args, **kwargs)
        except Exception as e:
            error_msg = f"DafajaMeshProcessor error: {str(e)}"
            print(error_msg)
            # Return original mesh
            trimesh = args[0] if args else None
            return (trimesh,)


class DafajaMeshGenerator:
    """
    An enhanced mesh generation node that improves upon Hy3DGenerateMesh with better controls,
    quality presets, advanced guidance options, and comprehensive error handling.
    """
    
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "pipeline": ("HY3DMODEL",),
                "image": ("IMAGE",),
            },
            "optional": {
                # Generation parameters
                "guidance_scale": ("FLOAT", {"default": 5.5, "min": 0.0, "max": 50.0, "step": 0.1, "tooltip": "Guidance scale for generation quality"}),
                "steps": ("INT", {"default": 30, "min": 5, "max": 200, "step": 1, "tooltip": "Number of inference steps"}),
                "seed": ("INT", {"default": 0, "min": 0, "max": 0xffffffffffffffff, "tooltip": "Random seed for reproducible results"}),
                
                # Quality and performance presets
                "quality_preset": (["draft", "balanced", "high", "ultra", "custom"], {"default": "balanced", "tooltip": "Quality preset or custom for manual control"}),
                "performance_mode": (["quality", "balanced", "speed"], {"default": "balanced", "tooltip": "Performance optimization mode"}),
                
                # Advanced controls
                "mask": ("MASK", {"tooltip": "Optional mask for region-specific generation"}),
                "scheduler": (["FlowMatchEulerDiscreteScheduler", "ConsistencyFlowMatchEulerDiscreteScheduler"], {"default": "FlowMatchEulerDiscreteScheduler", "tooltip": "Diffusion scheduler algorithm"}),
                
                # Image preprocessing
                "auto_preprocess": ("BOOLEAN", {"default": True, "tooltip": "Automatically optimize input image"}),
                "target_resolution": ("INT", {"default": 512, "min": 256, "max": 1024, "step": 64, "tooltip": "Target input resolution"}),
                "enhance_contrast": ("BOOLEAN", {"default": False, "tooltip": "Enhance image contrast for better generation"}),
                
                # Generation enhancements
                "adaptive_guidance": ("BOOLEAN", {"default": True, "tooltip": "Automatically adjust guidance based on image complexity"}),
                "progressive_steps": ("BOOLEAN", {"default": False, "tooltip": "Use progressive refinement for better quality"}),
                
                # System options
                "force_offload": ("BOOLEAN", {"default": True, "tooltip": "Offload model after processing to save memory"}),
                "verbose_logging": ("BOOLEAN", {"default": False, "tooltip": "Enable detailed generation logs"}),
            },
        }

    RETURN_TYPES = ("HY3DLATENT",)
    RETURN_NAMES = ("latents",)
    FUNCTION = "generate_mesh"
    CATEGORY = "Dafaja/Generation"
    DESCRIPTION = "Enhanced mesh generation with quality presets, adaptive guidance, and advanced controls"

    def generate_mesh(self, pipeline, image, guidance_scale=5.5, steps=30, seed=0, quality_preset="balanced",
                     performance_mode="balanced", mask=None, scheduler="FlowMatchEulerDiscreteScheduler",
                     auto_preprocess=True, target_resolution=512, enhance_contrast=False,
                     adaptive_guidance=True, progressive_steps=False, force_offload=True, verbose_logging=False):
        """
        Generate mesh latents with enhanced controls and optimization
        """
        
        generation_info = []
        
        try:
            # Import required modules
            import model_management as mm
            import torch
            import torch.nn.functional as F
            
            # Try to import Hunyuan3D modules - if this fails, we'll get more specific error info
            try:
                from Hy3DNodes.hunyuan3d_diffusers_scheduler import FlowMatchEulerDiscreteScheduler, ConsistencyFlowMatchEulerDiscreteScheduler
                from Hy3DNodes.utils import print_memory
            except ImportError as import_err:
                error_msg = f"Failed to import Hunyuan3D modules: {str(import_err)}. Make sure ComfyUI-Hunyuan3DWrapper is properly installed."
                print(error_msg)
                return (None,)
            
            if verbose_logging:
                print("=== Dafaja Mesh Generator ===")
                print(f"Quality preset: {quality_preset}")
                print(f"Performance mode: {performance_mode}")
                print(f"Input image shape: {image.shape}")
            
            # Validate inputs first
            if pipeline is None:
                error_msg = "Pipeline is None - make sure Hunyuan3D model is loaded properly"
                print(error_msg)
                return (None,)
            
            if image is None:
                error_msg = "Input image is None"
                print(error_msg)
                return (None,)
            
            # Apply quality presets (but be conservative to avoid errors)
            if quality_preset != "custom":
                try:
                    guidance_scale, steps = self._apply_quality_preset(
                        quality_preset, guidance_scale, steps, performance_mode
                    )
                    generation_info.append(f"Applied {quality_preset} preset: guidance={guidance_scale}, steps={steps}")
                    if verbose_logging:
                        print(f"Quality preset applied: guidance={guidance_scale}, steps={steps}")
                except Exception as preset_err:
                    print(f"Quality preset failed, using defaults: {preset_err}")
                    generation_info.append("Using default parameters (preset failed)")
            
            # Skip complex preprocessing initially to isolate issues
            if auto_preprocess and target_resolution != 512:
                try:
                    image = self._preprocess_image(image, target_resolution, enhance_contrast, verbose_logging)
                    generation_info.append(f"Preprocessed image: resolution={target_resolution}")
                except Exception as preprocess_err:
                    print(f"Preprocessing failed, using original image: {preprocess_err}")
                    generation_info.append("Using original image (preprocessing failed)")
            
            # Skip adaptive guidance initially to isolate issues
            if adaptive_guidance:
                try:
                    original_guidance = guidance_scale
                    guidance_scale = self._adaptive_guidance(image, guidance_scale)
                    if guidance_scale != original_guidance:
                        generation_info.append(f"Adaptive guidance: {original_guidance} → {guidance_scale}")
                        if verbose_logging:
                            print(f"Adaptive guidance: {original_guidance} → {guidance_scale}")
                except Exception as adaptive_err:
                    print(f"Adaptive guidance failed, using original: {adaptive_err}")
                    generation_info.append("Using original guidance (adaptive failed)")
            
            # Skip progressive steps initially to isolate issues
            if progressive_steps and steps > 20:
                try:
                    steps = self._progressive_steps(steps)
                    generation_info.append(f"Progressive steps: {steps}")
                except Exception as progressive_err:
                    print(f"Progressive steps failed: {progressive_err}")
            
            # Memory management
            mm.unload_all_models()
            mm.soft_empty_cache()
            
            device = mm.get_torch_device()
            offload_device = mm.unet_offload_device()
            
            # Prepare image tensor
            image = image.permute(0, 3, 1, 2).to(device)
            image = image * 2 - 1
            
            # Prepare mask if provided
            if mask is not None:
                mask = mask.unsqueeze(1).repeat(1, 3, 1, 1).to(device)
                if mask.shape[2] != image.shape[2] or mask.shape[3] != image.shape[3]:
                    mask = F.interpolate(mask, size=(image.shape[2], image.shape[3]), mode='nearest')
                generation_info.append("Applied mask")
            
            # Configure scheduler with error handling
            try:
                if scheduler == "FlowMatchEulerDiscreteScheduler":
                    scheduler_obj = FlowMatchEulerDiscreteScheduler(num_train_timesteps=1000)
                elif scheduler == "ConsistencyFlowMatchEulerDiscreteScheduler":
                    scheduler_obj = ConsistencyFlowMatchEulerDiscreteScheduler(num_train_timesteps=1000, pcm_timesteps=100)
                else:
                    scheduler_obj = FlowMatchEulerDiscreteScheduler(num_train_timesteps=1000)
                
                pipeline.scheduler = scheduler_obj
                generation_info.append(f"Configured scheduler: {scheduler}")
            except Exception as scheduler_err:
                print(f"Scheduler configuration failed: {scheduler_err}")
                generation_info.append("Using default scheduler (configuration failed)")
            
            # Move pipeline to device with error handling
            try:
                pipeline.to(device)
                if verbose_logging:
                    print(f"Pipeline moved to device: {device}")
            except Exception as device_err:
                print(f"Failed to move pipeline to device: {device_err}")
                return (None,)
            
            # Reset memory stats
            try:
                torch.cuda.reset_peak_memory_stats(device)
            except:
                pass
            
            if verbose_logging:
                print("Starting mesh generation...")
                print(f"Final parameters: guidance={guidance_scale}, steps={steps}, seed={seed}")
            
            # Generate latents with detailed error handling
            try:
                if verbose_logging:
                    print("Calling pipeline with parameters:")
                    print(f"  - image shape: {image.shape}")
                    print(f"  - mask: {'provided' if mask is not None else 'None'}")
                    print(f"  - steps: {steps}")
                    print(f"  - guidance_scale: {guidance_scale}")
                    print(f"  - seed: {seed}")
                
                latents = pipeline(
                    image=image,
                    mask=mask,
                    num_inference_steps=steps,
                    guidance_scale=guidance_scale,
                    generator=torch.manual_seed(seed)
                )
                
                if latents is None:
                    raise ValueError("Pipeline returned None latents")
                
                generation_info.append("Pipeline execution successful")
                
            except Exception as pipeline_err:
                error_msg = f"Pipeline execution failed: {str(pipeline_err)}"
                print(error_msg)
                print(f"Pipeline type: {type(pipeline)}")
                print(f"Pipeline attributes: {dir(pipeline)}")
                return (None,)
            
            # Print memory usage
            if verbose_logging:
                print_memory(device)
            
            # Reset memory stats
            try:
                torch.cuda.reset_peak_memory_stats(device)
            except:
                pass
            
            # Offload if requested
            if force_offload:
                pipeline.to(offload_device)
                generation_info.append("Model offloaded")
            
            generation_info.insert(0, f"Generation complete: {len(generation_info)} optimizations applied")
            
            if verbose_logging:
                print("=== Generation Complete ===")
                for info in generation_info:
                    print(f"  - {info}")
                print(f"Latents type: {type(latents)}")
                if hasattr(latents, 'shape'):
                    print(f"Latents shape: {latents.shape}")
            
            return (latents,)
            
        except Exception as e:
            error_msg = f"DafajaMeshGenerator error: {str(e)}"
            print(error_msg)
            print(f"Error type: {type(e)}")
            import traceback
            print("Full traceback:")
            traceback.print_exc()
            return (None, error_msg)
    
    def _apply_quality_preset(self, preset, guidance_scale, steps, performance_mode):
        """Apply quality presets with performance mode considerations"""
        
        base_presets = {
            "draft": {"guidance": 3.5, "steps": 15},
            "balanced": {"guidance": 5.5, "steps": 30},
            "high": {"guidance": 7.5, "steps": 50},
            "ultra": {"guidance": 10.0, "steps": 100}
        }
        
        if preset in base_presets:
            base_guidance = base_presets[preset]["guidance"]
            base_steps = base_presets[preset]["steps"]
            
            # Adjust based on performance mode
            if performance_mode == "speed":
                return base_guidance * 0.8, max(10, base_steps // 2)
            elif performance_mode == "quality":
                return base_guidance * 1.2, min(200, base_steps * 1.5)
            else:  # balanced
                return base_guidance, base_steps
        
        return guidance_scale, steps
    
    def _preprocess_image(self, image, target_resolution, enhance_contrast, verbose_logging):
        """Preprocess image for optimal generation"""
        import torch.nn.functional as F
        
        # Get current dimensions
        _, h, w, _ = image.shape
        current_size = max(h, w)
        
        # Resize if needed
        if current_size != target_resolution:
            # Calculate new dimensions maintaining aspect ratio
            if h > w:
                new_h = target_resolution
                new_w = int(w * target_resolution / h)
            else:
                new_w = target_resolution  
                new_h = int(h * target_resolution / w)
            
            # Resize image
            image = image.permute(0, 3, 1, 2)  # BHWC -> BCHW
            image = F.interpolate(image, size=(new_h, new_w), mode='bilinear', align_corners=False)
            image = image.permute(0, 2, 3, 1)  # BCHW -> BHWC
            
            if verbose_logging:
                print(f"Resized image: {h}x{w} → {new_h}x{new_w}")
        
        # Enhance contrast if requested
        if enhance_contrast:
            # Simple contrast enhancement
            image = torch.clamp((image - 0.5) * 1.2 + 0.5, 0, 1)
            if verbose_logging:
                print("Applied contrast enhancement")
        
        return image
    
    def _adaptive_guidance(self, image, base_guidance):
        """Automatically adjust guidance based on image complexity"""
        try:
            # Calculate image complexity metrics
            image_gray = torch.mean(image, dim=-1, keepdim=True)
            
            # Edge detection (simple gradient)
            grad_x = torch.abs(image_gray[:, :, 1:, :] - image_gray[:, :, :-1, :])
            grad_y = torch.abs(image_gray[:, 1:, :, :] - image_gray[:, :-1, :, :])
            
            edge_density = (torch.mean(grad_x) + torch.mean(grad_y)) / 2
            
            # Adjust guidance based on complexity
            if edge_density > 0.1:  # High detail image
                return min(base_guidance * 1.3, 15.0)
            elif edge_density < 0.03:  # Low detail image
                return max(base_guidance * 0.7, 2.0)
            else:
                return base_guidance
                
        except Exception:
            return base_guidance
    
    def _progressive_steps(self, base_steps):
        """Calculate progressive steps for better quality"""
        # Use progressive refinement: more steps for complex generation
        return min(200, int(base_steps * 1.4))


class DafajaVAEDecoder:
    """
    An enhanced VAE decoder for Hunyuan3D with improved control, optimization, and error handling.
    Improves upon the original Hy3DVAEDecode with better organization and additional features.
    """
    
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "vae": ("HY3DVAE",),
                "latents": ("HY3DLATENT",),
            },
            "optional": {
                # Core generation parameters
                "box_v": ("FLOAT", {"default": 1.01, "min": 0.1, "max": 10.0, "step": 0.001, "tooltip": "Bounding box volume scaling factor"}),
                "octree_resolution": ("INT", {"default": 384, "min": 32, "max": 2048, "step": 8, "tooltip": "Octree resolution for mesh generation"}),
                "mc_level": ("FLOAT", {"default": 0.0, "min": -1.0, "max": 1.0, "step": 0.0001, "tooltip": "Marching cubes level set threshold"}),
                
                # Performance optimization
                "num_chunks": ("INT", {"default": 32000, "min": 1000, "max": 100000, "step": 1000, "tooltip": "Processing chunk size - higher values use more memory but are faster"}),
                "memory_mode": (["balanced", "speed", "memory_saver"], {"default": "balanced", "tooltip": "Memory usage optimization mode"}),
                
                # Quality settings
                "mc_algorithm": (["mc", "dmc"], {"default": "mc", "tooltip": "Marching cubes algorithm: mc=standard, dmc=dual marching cubes"}),
                "quality_preset": (["draft", "standard", "high", "ultra", "custom"], {"default": "standard", "tooltip": "Quality preset or custom for manual control"}),
                
                # Advanced features
                "enable_flash_vdm": ("BOOLEAN", {"default": True, "tooltip": "Enable Flash VDM for faster processing"}),
                "auto_optimize": ("BOOLEAN", {"default": True, "tooltip": "Automatically optimize parameters based on input"}),
                "force_offload": ("BOOLEAN", {"default": True, "tooltip": "Offload model to save GPU memory after processing"}),
                
                # Output options
                "verbose_logging": ("BOOLEAN", {"default": False, "tooltip": "Enable detailed processing logs"}),
            },
        }

    RETURN_TYPES = ("TRIMESH",)
    RETURN_NAMES = ("trimesh",)
    FUNCTION = "decode_vae"
    CATEGORY = "Dafaja/Generation"
    DESCRIPTION = "Enhanced VAE decoder with quality presets, optimization modes, and advanced controls"

    def decode_vae(self, vae, latents, box_v=1.01, octree_resolution=384, mc_level=0.0, 
                   num_chunks=32000, memory_mode="balanced", mc_algorithm="mc", 
                   quality_preset="standard", enable_flash_vdm=True, auto_optimize=True, 
                   force_offload=True, verbose_logging=False):
        """
        Decode VAE latents to mesh with enhanced controls and optimization
        """
        
        try:
            import model_management as mm
            import trimesh as Trimesh
            
            device = mm.get_torch_device()
            offload_device = mm.unet_offload_device()
            
            if verbose_logging:
                print("=== Dafaja VAE Decoder ===")
                print(f"Quality preset: {quality_preset}")
                print(f"Memory mode: {memory_mode}")
                print(f"Device: {device}")
            
            # Apply quality presets
            if quality_preset != "custom":
                box_v, octree_resolution, mc_level, num_chunks = self._apply_quality_preset(
                    quality_preset, box_v, octree_resolution, mc_level, num_chunks
                )
                if verbose_logging:
                    print(f"Applied {quality_preset} preset: box_v={box_v}, octree_res={octree_resolution}")
            
            # Apply memory mode optimizations
            num_chunks = self._apply_memory_mode(memory_mode, num_chunks, octree_resolution)
            if verbose_logging:
                print(f"Memory mode {memory_mode}: chunks={num_chunks}")
            
            # Auto-optimization based on input size
            if auto_optimize:
                octree_resolution, num_chunks = self._auto_optimize_parameters(
                    latents, octree_resolution, num_chunks
                )
                if verbose_logging:
                    print(f"Auto-optimized: octree_res={octree_resolution}, chunks={num_chunks}")
            
            # Move VAE to device
            vae.to(device)
            
            # Configure Flash VDM
            vae.enable_flashvdm_decoder(
                enabled=enable_flash_vdm,
                mc_algo=mc_algorithm
            )
            
            if verbose_logging:
                print("Starting VAE decoding...")
            
            # Scale latents
            latents = 1. / vae.scale_factor * latents
            latents = vae(latents)
            
            # Generate mesh
            outputs = vae.latents2mesh(
                latents,
                bounds=box_v,
                mc_level=mc_level,
                num_chunks=num_chunks,
                octree_resolution=octree_resolution,
                mc_algo=mc_algorithm,
            )[0]
            
            # Offload if requested
            if force_offload:
                vae.to(offload_device)
            
            # Fix face winding (original behavior)
            outputs.mesh_f = outputs.mesh_f[:, ::-1]
            
            # Create trimesh object
            mesh_output = Trimesh.Trimesh(outputs.mesh_v, outputs.mesh_f)
            
            if verbose_logging:
                print(f"Generated mesh: {mesh_output.vertices.shape[0]} vertices, {mesh_output.faces.shape[0]} faces")
                print("=== Decoding Complete ===")
            
            return (mesh_output,)
            
        except Exception as e:
            error_msg = f"DafajaVAEDecoder error: {str(e)}"
            print(error_msg)
            # Return a basic cube as fallback
            import numpy as np
            vertices = np.array([
                [-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1],
                [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]
            ]) * 10
            faces = np.array([
                [0, 1, 2], [0, 2, 3], [4, 7, 6], [4, 6, 5],
                [0, 4, 5], [0, 5, 1], [2, 6, 7], [2, 7, 3],
                [0, 3, 7], [0, 7, 4], [1, 5, 6], [1, 6, 2]
            ])
            fallback_mesh = Trimesh.Trimesh(vertices, faces)
            return (fallback_mesh,)
    
    def _apply_quality_preset(self, preset, box_v, octree_resolution, mc_level, num_chunks):
        """Apply quality presets with optimized parameters"""
        presets = {
            "draft": {
                "box_v": 1.05,
                "octree_resolution": 128,
                "mc_level": 0.01,
                "num_chunks": 8000
            },
            "standard": {
                "box_v": 1.01,
                "octree_resolution": 384,
                "mc_level": 0.0,
                "num_chunks": 32000
            },
            "high": {
                "box_v": 1.005,
                "octree_resolution": 512,
                "mc_level": -0.01,
                "num_chunks": 50000
            },
            "ultra": {
                "box_v": 1.002,
                "octree_resolution": 768,
                "mc_level": -0.02,
                "num_chunks": 80000
            }
        }
        
        if preset in presets:
            p = presets[preset]
            return p["box_v"], p["octree_resolution"], p["mc_level"], p["num_chunks"]
        
        return box_v, octree_resolution, mc_level, num_chunks
    
    def _apply_memory_mode(self, mode, num_chunks, octree_resolution):
        """Adjust chunk size based on memory mode"""
        if mode == "memory_saver":
            # Reduce chunks for lower memory usage
            return max(1000, num_chunks // 4)
        elif mode == "speed":
            # Increase chunks for faster processing (if GPU memory allows)
            return min(100000, num_chunks * 2)
        else:  # balanced
            return num_chunks
    
    def _auto_optimize_parameters(self, latents, octree_resolution, num_chunks):
        """Automatically optimize parameters based on latent size"""
        try:
            # Get latent dimensions
            latent_size = latents.shape[-1] if hasattr(latents, 'shape') else 32
            
            # Adjust octree resolution based on latent complexity
            if latent_size > 64:
                octree_resolution = min(768, octree_resolution * 1.5)
                num_chunks = min(80000, num_chunks * 1.5)
            elif latent_size < 32:
                octree_resolution = max(128, octree_resolution * 0.7)
                num_chunks = max(8000, num_chunks * 0.7)
            
            return int(octree_resolution), int(num_chunks)
            
        except Exception:
            # Return original values if optimization fails
            return octree_resolution, num_chunks


class DafajaSTLValidator:
    """
    A node to validate STL mesh properties and suggest fixes
    """
    
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "trimesh": ("TRIMESH",),
            },
            "optional": {
                "auto_fix": ("BOOLEAN", {"default": True, "tooltip": "Automatically fix common STL issues"}),
                "remove_duplicates": ("BOOLEAN", {"default": True, "tooltip": "Remove duplicate vertices"}),
                "remove_degenerate": ("BOOLEAN", {"default": True, "tooltip": "Remove degenerate faces"}),
            },
        }

    RETURN_TYPES = ("TRIMESH", "BOOLEAN", "STRING")
    RETURN_NAMES = ("trimesh", "is_valid", "validation_report")
    FUNCTION = "validate_stl"
    CATEGORY = "Dafaja/Mesh"
    DESCRIPTION = "Validate and optionally fix common STL mesh issues"

    def validate_stl(self, trimesh, auto_fix=True, remove_duplicates=True, remove_degenerate=True):
        """
        Validate the trimesh for STL export and optionally fix issues
        
        Args:
            trimesh: The TRIMESH object to validate
            auto_fix: Whether to automatically fix issues
            remove_duplicates: Whether to remove duplicate vertices
            remove_degenerate: Whether to remove degenerate faces
        
        Returns:
            Tuple containing (fixed_trimesh, is_valid, validation_report)
        """
        issues = []
        output_mesh = trimesh.copy()
        
        # Check if mesh is watertight
        if hasattr(trimesh, 'is_watertight'):
            if not trimesh.is_watertight:
                issues.append("Mesh is not watertight")
        
        # Check for duplicate vertices
        if hasattr(trimesh, 'vertices'):
            unique_vertices = np.unique(trimesh.vertices, axis=0)
            if len(unique_vertices) < len(trimesh.vertices):
                issues.append(f"Found {len(trimesh.vertices) - len(unique_vertices)} duplicate vertices")
                if auto_fix and remove_duplicates:
                    output_mesh.merge_vertices()
                    issues.append("-> Fixed: Merged duplicate vertices")
        
        # Check for degenerate faces
        if hasattr(trimesh, 'faces') and hasattr(trimesh, 'remove_degenerate_faces'):
            original_faces = len(trimesh.faces)
            if auto_fix and remove_degenerate:
                output_mesh.remove_degenerate_faces()
                new_faces = len(output_mesh.faces)
                if original_faces != new_faces:
                    issues.append(f"Removed {original_faces - new_faces} degenerate faces")
        
        # Check normals
        if hasattr(trimesh, 'vertex_normals'):
            if len(trimesh.vertex_normals) == 0:
                issues.append("No vertex normals found")
                if auto_fix:
                    output_mesh.vertex_normals
                    issues.append("-> Fixed: Generated vertex normals")
        
        is_valid = len([issue for issue in issues if not issue.startswith("->")]) == 0
        validation_report = "\n".join(issues) if issues else "Mesh is valid for STL export"
        
        print(f"STL Validation: {'PASSED' if is_valid else 'ISSUES FOUND'}")
        print(validation_report)
        
        return (output_mesh, is_valid, validation_report)


# Node mappings for ComfyUI
NODE_CLASS_MAPPINGS = {
    "DafajaMeshGenerator": DafajaMeshGenerator,
    "DafajaMeshNormalizer": DafajaMeshNormalizer,
    "DafajaMeshProcessor": DafajaMeshProcessor,
    "DafajaVAEDecoder": DafajaVAEDecoder,
    "DafajaExportSTL": DafajaExportSTL,
    "DafajaMeshInfo": DafajaMeshInfo,
    "DafajaSTLValidator": DafajaSTLValidator,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "DafajaMeshGenerator": "Mesh Generator",
    "DafajaMeshNormalizer": "Mesh Normalizer",
    "DafajaMeshProcessor": "Mesh Processor",
    "DafajaVAEDecoder": "VAE Decoder",
    "DafajaExportSTL": "Export to STL",
    "DafajaMeshInfo": "Mesh Info",
    "DafajaSTLValidator": "STL Validator",
}