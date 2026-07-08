# Feature Specification: Static OpenStreetMap Image Rendering

**Feature Branch**: `001-osm-static-map`

**Created**: 2026-07-07

**Status**: Draft

**Input**: User description: "local mcp server build using mcp.server.fastmcp and uv to serve open street maps. Start with a feature that will render a map image using static map API given the coordinates of the center and width and heights of the area to be displayed in kilometers. Expose the parameters that this api has as tool params with default values. Ask me whenever you are not sure"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Render a map for a place and area size (Priority: P1)

A caller (an AI assistant or a person driving one) wants to see what a location looks like on a
map. They provide a center point (latitude and longitude) and how large an area to show, expressed
as a width and height in kilometers. They receive a rendered map image of that area, displayed
directly in their client, without having to think about zoom levels, tiles, or pixel math.

**Why this priority**: This is the core value of the feature and a self-sufficient MVP. Without it,
nothing else matters; with it alone, the tool is already useful.

**Independent Test**: Call the tool with only a center latitude, center longitude, width in km, and
height in km for a well-known location (e.g., a city center). Verify an image is returned inline and
that it depicts the expected area at roughly the requested extent.

**Acceptance Scenarios**:

1. **Given** a valid center (lat, lon) and a width and height in kilometers, **When** the caller
   invokes the render tool with only those four inputs, **Then** a map image covering at least that
   area, centered on the given point, is returned inline in the response.
2. **Given** the same center but a larger km width/height, **When** the tool is invoked, **Then** the
   returned image shows a larger (more zoomed-out) area than the smaller request.
3. **Given** a center near a recognizable feature (coastline, river, major road), **When** the map is
   rendered, **Then** that feature appears in a position consistent with the requested center and
   extent.

---

### User Story 2 - Customize appearance and output size (Priority: P2)

A caller wants control over how the map looks and how large the image is: the map style, the image
file format, the output resolution in pixels, and whether to render at high-DPI (retina) quality.
Each of these is optional and has a sensible default, so the caller only sets what they care about.

**Why this priority**: Adds meaningful flexibility and directly fulfills the request to expose the
underlying service's parameters as tool inputs with defaults — but the feature is already usable
without it.

**Independent Test**: Render the same location twice, once with defaults and once overriding style,
format, and pixel dimensions; verify the two images differ accordingly (e.g., different visual
theme, different file format, larger pixel size) and that omitting all optional parameters still
succeeds using the documented defaults.

**Acceptance Scenarios**:

1. **Given** a valid center and km extent and no optional parameters, **When** the tool is invoked,
   **Then** it renders using the documented default style, format, resolution, and scale.
2. **Given** an explicit map style different from the default, **When** the tool is invoked, **Then**
   the returned image uses that style.
3. **Given** explicit output pixel width and height, **When** the tool is invoked, **Then** the
   returned image has those pixel dimensions (subject to the service's maximum).
4. **Given** an explicit image format (e.g., JPEG instead of the default), **When** the tool is
   invoked, **Then** the returned image is in that format.

---

### User Story 3 - Clear handling of bad input and service problems (Priority: P3)

A caller sometimes supplies invalid inputs (out-of-range coordinates, non-positive sizes) or the
rendering service is unavailable, rate-limited, or not configured with credentials. In every such
case the caller gets a clear, actionable message explaining what went wrong, and the server keeps
running to handle the next request.

**Why this priority**: Essential for a trustworthy tool, but only relevant once the happy path
(US1) exists.

**Independent Test**: Invoke the tool with each of a defined set of invalid inputs and with the
service credential deliberately missing; verify each returns a descriptive error and that the server
does not crash or hang.

**Acceptance Scenarios**:

1. **Given** a latitude outside [-90, 90] or a longitude outside [-180, 180], **When** the tool is
   invoked, **Then** it returns a clear validation error naming the offending input and does not call
   the rendering service.
2. **Given** a width or height in km (or pixels) that is zero or negative, **When** the tool is
   invoked, **Then** it returns a clear validation error.
3. **Given** no valid service credential is configured, **When** the tool is invoked, **Then** it
   returns a message indicating that configuration is required, rather than an opaque failure.
4. **Given** the rendering service returns an error or times out, **When** the tool is invoked,
   **Then** the caller receives a message describing the upstream failure and the server remains
   available for subsequent calls.

---

### Edge Cases

- **Extent much larger than the map can show** (e.g., thousands of km): if the requested area
  produces a geographic bounding box that exceeds valid coordinate ranges, the tool **returns a clear
  error** ("area too large to render") rather than rendering a misleading or empty image.
- **Very small extent** (e.g., 0.05 km): the tool renders at the closest supported detail level.
- **Center near the poles**: km-to-degrees conversion distorts near the poles (Mercator); for normal
  extents the map is still produced with distortion accepted, but a center/extent that pushes the
  bounding box outside valid latitude bounds is **rejected with a clear error**.
- **Area spanning the antimeridian** (near ±180° longitude): a request whose bounding box would cross
  ±180° is **rejected with a clear error** (out of scope for this version — antimeridian wrapping is a
  future enhancement).
- **Output resolution above the service maximum**: the tool **returns a clear error** naming the
  maximum allowed image dimensions (it does not silently shrink the request).
- **Unsupported style or format value**: the tool returns a clear error listing acceptable values
  rather than passing an invalid value downstream.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST expose a single tool that renders a static map image of a geographic
  area from OpenStreetMap-based data.
- **FR-002**: The tool MUST accept a center latitude and longitude in decimal degrees as required
  inputs.
- **FR-003**: The tool MUST accept the area extent as a width and a height in kilometers as required
  inputs, and the rendered image MUST cover at least that geographic area, centered on the given
  point.
- **FR-004**: The tool MUST automatically determine the zoom/detail level needed to fit the requested
  kilometer extent into the output image; the caller MUST NOT be required to supply a zoom level.
- **FR-005**: The tool MUST accept output image width and height in pixels as optional inputs, each
  with a documented default (approximately 800×600).
- **FR-006**: The tool MUST expose the rendering service's presentation parameters — at minimum map
  style, image format, and high-DPI (retina) scale — as optional inputs, each with a documented
  default and each overridable independently.
- **FR-007**: The tool MUST be invocable with only the four core inputs (center latitude, center
  longitude, width in km, height in km); all other parameters MUST fall back to their defaults.
- **FR-008**: The system MUST return the rendered image inline in the tool response so the client can
  display it directly, without writing the image to disk.
- **FR-009**: The system MUST validate inputs before rendering — latitude within [-90, 90], longitude
  within [-180, 180], and all kilometer and pixel dimensions strictly positive — and MUST reject
  invalid input with a clear, actionable error that names the offending value.
- **FR-010**: The system MUST obtain the rendering service credential from its environment or
  configuration, and MUST NOT contain a hardcoded credential; if the credential is missing or
  rejected, the tool MUST return a message indicating that configuration is required.
- **FR-011**: The system MUST handle rendering-service failures (timeouts, rate limiting,
  non-success responses) by returning a descriptive error, without raising an unhandled exception or
  terminating the server.
- **FR-012**: The system MUST run as a locally launched MCP server (started by the client) and MUST
  NOT depend on any long-running hosted service of its own beyond the external rendering API.
- **FR-013**: The tool's inputs and their defaults, valid ranges, and accepted enumerated values
  (styles, formats) MUST be documented in the tool's own interface description.

### Key Entities *(include if feature involves data)*

- **Map Request**: The caller's intent — center point (latitude, longitude), area extent
  (width_km, height_km), output resolution (width_px, height_px), and presentation options (style,
  format, scale). The four core inputs are required; the rest are optional with defaults.
- **Rendered Map Image**: The result — binary image content with a format and pixel dimensions,
  returned inline to the caller.
- **Service Configuration**: The credential and settings the server needs to reach the external
  rendering service, sourced from the environment.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A caller can obtain a correct map image for a valid location by supplying only four
  inputs (center latitude, center longitude, width in km, height in km).
- **SC-002**: For a set of representative locations and extents, the rendered image's geographic
  coverage includes the full requested area centered on the requested point (verified by inspection
  against known landmarks), for at least 95% of cases.
- **SC-004**: 100% of a defined set of invalid inputs (out-of-range coordinates, non-positive
  dimensions, missing credential) produce a clear error message, and none crash or hang the server.
- **SC-005**: Overriding a presentation parameter (style, format, or pixel size) produces a
  correspondingly different image, demonstrably distinct from the default render for the same
  location.
- **SC-006**: Every optional parameter has a documented default, such that a caller can discover and
  use the tool without reading external documentation.

(SC-004..SC-006 keep their original numbers; there is intentionally no SC-003 — see Non-Goals.)

### Non-Goals

- **Render latency (formerly SC-003)**: response time is dominated by the external rendering service
  and the network, which this feature does not control. A hard latency target (e.g. "under 5 s") is
  therefore **not** a verified success criterion — it is a soft expectation only, with no test or
  benchmark task.

## Assumptions

- The MCP server is implemented in Python using `mcp.server.fastmcp`, dependency-managed with `uv`,
  and launched locally by the client over stdio — per the user's stated constraints.
- Rendering uses the **Geoapify Static Maps API** (OpenStreetMap-based). A Geoapify API key is
  supplied to the server via an environment variable (e.g., `GEOAPIFY_API_KEY`); no key is stored in
  source.
- The kilometer extent is converted to a geographic bounding box that the rendering service is asked
  to cover; the service auto-fits the center and zoom to that box. Conversion from kilometers to
  degrees uses a standard spherical approximation, with minor distortion near the poles accepted for
  this version.
- Coordinates are decimal degrees in WGS84.
- Default presentation values (to be finalized in planning): map style `osm-bright` (or another
  OSM-based Geoapify style), image format `png`, retina scale `1×`, output resolution `800×600`.
- This first feature renders a **base map only**. Overlays such as markers, paths, and polygons are
  out of scope for this feature even though the underlying service supports them; they can be added
  as later features.
- Network access to the rendering service is available when the tool is invoked.

## Dependencies

- A Geoapify account and API key (free tier is sufficient for development).
- Internet connectivity from the machine running the MCP server to the Geoapify endpoint.
