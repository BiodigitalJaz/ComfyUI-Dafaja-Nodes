# ComfyUI-Dafaja-Nodes

A collection of custom nodes for ComfyUI focused on 3D mesh processing and STL export functionality.

## Features

### DafajaMeshGenerator
- **Purpose**: Enhanced mesh generation with quality presets, adaptive guidance, and advanced controls
- **Improvements over Hy3DGenerateMesh**:
  - Quality presets (draft/balanced/high/ultra) for easy optimization
  - Performance modes (quality/balanced/speed) for different hardware
  - Automatic image preprocessing with resolution targeting
  - Adaptive guidance based on image complexity analysis
  - Progressive steps for enhanced refinement
  - Comprehensive generation reporting
  - Enhanced contrast and preprocessing options
  - Better error handling and memory management

**Inputs**:
- `pipeline` (HY3DMODEL): The Hunyuan3D model for generation
- `image` (IMAGE): Input image for mesh generation
- `guidance_scale` (FLOAT, optional): Guidance strength (default: 5.5, range: 0.0-50.0)
- `steps` (INT, optional): Inference steps (default: 30, range: 5-200)
- `seed` (INT, optional): Random seed for reproducibility (default: 0)
- `quality_preset` (STRING, optional): Quality preset or custom (default: "balanced")
- `performance_mode` (STRING, optional): Performance optimization (default: "balanced")
- `mask` (MASK, optional): Optional generation mask
- `scheduler` (STRING, optional): Diffusion scheduler (default: "FlowMatchEulerDiscreteScheduler")
- `auto_preprocess` (BOOLEAN, optional): Auto image optimization (default: True)
- `target_resolution` (INT, optional): Target input resolution (default: 512, range: 256-1024)
- `enhance_contrast` (BOOLEAN, optional): Enhance image contrast (default: False)
- `adaptive_guidance` (BOOLEAN, optional): Auto-adjust guidance (default: True)
- `progressive_steps` (BOOLEAN, optional): Use progressive refinement (default: False)  
- `force_offload` (BOOLEAN, optional): Offload model after processing (default: True)
- `verbose_logging` (BOOLEAN, optional): Enable detailed logs (default: False)

**Outputs**:
- `latents` (HY3DLATENT): Generated mesh latents

**Note**: Enable `verbose_logging` to see detailed generation information in the console.

### DafajaMeshNormalizer
- **Purpose**: Normalize TRIMESH objects for 3D printing with full control over transformations
- **Features**:
  - Multiple unit conversion options (inches→mm, cm→mm, meters→mm, or none)
  - Configurable rotation on all axes (X, Y, Z)
  - Individual scaling on X, Y, Z axes
  - Auto-centering at origin
  - Auto-grounding (place bottom at Z=0)
  - Non-destructive processing (creates copy)
  - Full visibility and control over transformations

**Inputs**:
- `trimesh` (TRIMESH): The 3D mesh to normalize
- `unit_conversion` (STRING, optional): Type of unit conversion (default: "inches_to_mm")
- `rotation_x/y/z` (FLOAT, optional): Rotation angles in degrees (default: X=-90°, Y=0°, Z=0°)
- `apply_target_dimensions` (BOOLEAN, optional): Enable target dimension scaling (default: False)
- `target_width` (FLOAT, optional): Final width in millimeters (default: 50.0, range: 0.1-1000.0)
- `target_depth` (FLOAT, optional): Final depth in millimeters (default: 50.0, range: 0.1-1000.0)
- `target_height` (FLOAT, optional): Final height in millimeters (default: 50.0, range: 0.1-1000.0)
- `auto_center` (BOOLEAN, optional): Center mesh at origin (default: True)
- `auto_ground` (BOOLEAN, optional): Place bottom at Z=0 (default: True)

**Outputs**:
- `trimesh` (TRIMESH): Normalized mesh ready for export

### DafajaMeshProcessor
- **Purpose**: Comprehensive mesh processing with cleaning, optimization, and validation
- **Improvements over Hy3DPostprocessMesh**:
  - Better organization of processing steps
  - More granular control over operations
  - Configurable merge tolerance
  - Multiple face reduction methods
  - Advanced normal processing options
  - Watertight repair capabilities
  - Detailed processing reports
  - Verbose logging option

**Inputs**:
- `trimesh` (TRIMESH): The 3D mesh to process
- `remove_floaters` (BOOLEAN, optional): Remove disconnected components (default: True)
- `remove_degenerate_faces` (BOOLEAN, optional): Remove invalid faces (default: True)
- `merge_duplicate_vertices` (BOOLEAN, optional): Merge duplicate vertices (default: True)
- `merge_tolerance` (FLOAT, optional): Distance tolerance for merging (default: 1e-8)
- `reduce_faces` (BOOLEAN, optional): Enable face count reduction (default: True)
- `target_face_count` (INT, optional): Target number of faces (default: 40000)
- `reduction_method` (STRING, optional): Reduction aggressiveness (default: "moderate")
- `recalculate_normals` (BOOLEAN, optional): Recalculate normals (default: True)
- `smooth_normals` (BOOLEAN, optional): Apply normal smoothing (default: False)
- `smoothing_angle` (FLOAT, optional): Smoothing angle threshold (default: 30°)
- `fix_winding` (BOOLEAN, optional): Fix face winding order (default: True)
- `make_watertight` (BOOLEAN, optional): Attempt watertight repair (default: False)
- `remove_unreferenced` (BOOLEAN, optional): Remove unused vertices (default: True)
- `verbose_logging` (BOOLEAN, optional): Enable detailed logs (default: False)

**Outputs**:
- `trimesh` (TRIMESH): Processed mesh

**Note**: Processing details are shown in console when `verbose_logging` is enabled.

### DafajaVAEDecoder
- **Purpose**: Enhanced VAE decoder with quality presets, optimization modes, and advanced controls
- **Improvements over Hy3DVAEDecode**:
  - Quality presets (draft/standard/high/ultra) for easy optimization
  - Memory usage modes (memory_saver/balanced/speed)
  - Auto-optimization based on latent complexity
  - Enhanced error handling with fallback mesh
  - Detailed verbose logging option
  - Better parameter organization and tooltips
  - Expanded parameter ranges for fine control

**Inputs**:
- `vae` (HY3DVAE): The VAE model for decoding
- `latents` (HY3DLATENT): The latent representation to decode
- `box_v` (FLOAT, optional): Bounding box volume scaling (default: 1.01, range: 0.1-10.0)
- `octree_resolution` (INT, optional): Octree resolution for mesh generation (default: 384, range: 32-2048)
- `mc_level` (FLOAT, optional): Marching cubes threshold (default: 0.0, range: -1.0 to 1.0)
- `num_chunks` (INT, optional): Processing chunk size (default: 32000, range: 1000-100000)
- `memory_mode` (STRING, optional): Memory optimization mode (default: "balanced")
- `mc_algorithm` (STRING, optional): Marching cubes algorithm (default: "mc")
- `quality_preset` (STRING, optional): Quality preset or custom (default: "standard")
- `enable_flash_vdm` (BOOLEAN, optional): Enable Flash VDM (default: True)
- `auto_optimize` (BOOLEAN, optional): Auto-optimize parameters (default: True)
- `force_offload` (BOOLEAN, optional): Offload model after processing (default: True)
- `verbose_logging` (BOOLEAN, optional): Enable detailed logs (default: False)

**Outputs**:
- `trimesh` (TRIMESH): Generated 3D mesh

### DafajaExportSTL
- **Purpose**: Clean STL export focused solely on file output
- **Based on**: Hy3DExportMesh from ComfyUI-Hunyuan3DWrapper
- **Features**:
  - Binary STL format export for optimal file size
  - Configurable filename prefix
  - Option to save file or create temporary export
  - Proper path management using ComfyUI's folder system
  - No coordinate system modifications (use DafajaMeshNormalizer first)

**Inputs**:
- `trimesh` (TRIMESH): The 3D mesh to export (should be pre-normalized)
- `filename_prefix` (STRING): Prefix for the output filename (default: "3D/STL")
- `save_file` (BOOLEAN, optional): Whether to save permanently or create temp file (default: True)

**Outputs**:
- `stl_path` (STRING): Path to the exported STL file

### DafajaMeshInfo
- **Purpose**: Display detailed information about TRIMESH objects
- **Features**:
  - Vertex and face count
  - Volume calculation
  - Pass-through for mesh data
  - UI display of mesh statistics

**Inputs**:
- `trimesh` (TRIMESH): The 3D mesh to analyze

**Outputs**:
- `trimesh` (TRIMESH): Pass-through of the input mesh
- `vertices` (INT): Number of vertices
- `faces` (INT): Number of faces  
- `volume` (FLOAT): Calculated volume

### DafajaSTLValidator
- **Purpose**: Validate and fix common STL mesh issues
- **Features**:
  - Watertight mesh checking
  - Duplicate vertex detection and removal
  - Degenerate face detection and removal
  - Normal vector validation and generation
  - Automatic fixing capabilities

**Inputs**:
- `trimesh` (TRIMESH): The 3D mesh to validate
- `auto_fix` (BOOLEAN, optional): Automatically fix issues (default: True)
- `remove_duplicates` (BOOLEAN, optional): Remove duplicate vertices (default: True)
- `remove_degenerate` (BOOLEAN, optional): Remove degenerate faces (default: True)

**Outputs**:
- `trimesh` (TRIMESH): Validated/fixed mesh
- `is_valid` (BOOLEAN): Whether the mesh is valid for STL export
- `validation_report` (STRING): Detailed validation report

## Installation

1. Clone or download this repository to your ComfyUI custom_nodes directory:
   ```
   O:\ComfyUI_windows_portable\ComfyUI\custom_nodes\ComfyUI-Dafaja-Nodes\
   ```

2. Restart ComfyUI

3. The nodes will appear under the "Dafaja/Mesh" category

## Dependencies

- **trimesh**: For 3D mesh processing (usually comes with Hunyuan3D nodes)
- **numpy**: For numerical operations
- **pathlib**: For path management (built-in Python)

## Usage Example

1. Load a 3D mesh using existing nodes (e.g., from Hunyuan3D workflow)
2. Optionally use `DafajaMeshInfo` to inspect the mesh properties
3. Use `DafajaSTLValidator` to check and fix any issues
4. **Use `DafajaMeshNormalizer` to fix orientation, units, and positioning**
5. Use `DafajaExportSTL` to export the normalized mesh to STL format
6. The exported STL file path will be returned for further use

## Recommended Workflow Chain

**Complete enhanced workflow:**
```
Input Image → DafajaMeshGenerator → DafajaVAEDecoder → DafajaMeshProcessor → DafajaMeshNormalizer → DafajaExportSTL
```

**Alternative workflow for validation:**
```
Input Image → DafajaMeshGenerator → DafajaVAEDecoder → DafajaMeshProcessor → DafajaSTLValidator → DafajaMeshNormalizer → DafajaExportSTL
```

**Legacy workflow (using original nodes):**
```
Input Image → Hy3DGenerateMesh → Hy3DVAEDecode → DafajaMeshProcessor → DafajaMeshNormalizer → DafajaExportSTL
```

This separation allows you to:
- **See exactly what transformations are being applied**
- **Adjust parameters without re-exporting**
- **Reuse the normalizer for other export formats**
- **Debug coordinate system issues more easily**

## Workflow Integration

These nodes are designed to work seamlessly with the ComfyUI-Hunyuan3DWrapper workflow. They can be connected after any node that outputs a TRIMESH object, such as:
- Hy3DPostprocessMesh
- Hy3DApplyTexture  
- Hy3DVAEDecode
- And other mesh processing nodes

## File Formats

The STL export uses:
- **Binary STL**: Smaller file size, faster processing, industry standard for 3D printing

## Architecture & Workflow

### Separation of Concerns
- **DafajaMeshNormalizer**: Handles all coordinate system transformations, unit conversions, and positioning
- **DafajaExportSTL**: Focused solely on STL file export with no modifications

### Benefits of This Approach
1. **Transparency**: You can see exactly what transformations are applied
2. **Flexibility**: Adjust normalization parameters without re-exporting
3. **Reusability**: Use the normalizer for other export formats (OBJ, PLY, etc.)
4. **Debugging**: Easier to identify and fix coordinate system issues
5. **Performance**: Skip normalization if mesh is already correct

### Default Normalization Settings
- **Unit Conversion**: Inches → Millimeters (×25.4)
- **Rotation**: -90° around X-axis (fixes coordinate system)
- **Target Dimensions**: Disabled by default (preserves original proportions)
- **Centering**: Places mesh center at origin
- **Grounding**: Places mesh bottom at Z=0

### Transformation Order
1. **Rotations** (X, then Y, then Z)
2. **Unit Conversion** (multiply by conversion factor)
3. **Dimension Scaling** (only if apply_target_dimensions is True)
4. **Centering** (center at origin)
5. **Grounding** (place bottom at Z=0)

### Target Dimensions Control

The normalizer offers flexible dimension control with an on/off switch:

#### **Dimension Scaling Options:**
- **apply_target_dimensions = False** (default): Preserves original proportions after unit conversion
- **apply_target_dimensions = True**: Scales to exact target dimensions

#### **When to Use Each Mode:**

**📐 Keep Original Proportions (apply_target_dimensions = False):**
- Generated models that already have good proportions
- When you want natural sizing after unit conversion
- Objects where exact dimensions aren't critical
- Quick processing without size constraints

**🎯 Set Exact Dimensions (apply_target_dimensions = True):**
- 3D printing with specific size requirements
- Models that need to fit exact specifications
- Replacement parts or functional objects
- When dimensions are critical for your application

#### **Examples:**

**Original Proportions Mode:**
```
apply_target_dimensions = False
Result: Natural size after inches→mm conversion and other transforms
```

**Exact Dimensions Mode:**
```
apply_target_dimensions = True
target_width = 123
target_depth = 96  
target_height = 50
Result: Exactly 123×96×50mm final dimensions
```

### 🎯 **For Your 123×96×50mm Requirements:**
1. Set `apply_target_dimensions` = **True**
2. Set `target_width` = **123**
3. Set `target_depth` = **96**  
4. Set `target_height` = **50**

This will give you exactly 123×96×50mm final dimensions!

These defaults work well for most Hunyuan3D generated meshes, but can be adjusted as needed.

## Notes

- All nodes follow ComfyUI conventions for proper integration
- Error handling and validation included
- Console output provides detailed feedback
- Files are saved using ComfyUI's standard folder management system