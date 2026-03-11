# NEXUS ERP - Advanced Production Control & Kanban Execution System

## Overview
NEXUS ERP is a comprehensive, industry-grade Advanced Planning and Scheduling (APS) and Production Control Matrix. Designed to bridge the gap between digital capacity planning and physical manufacturing floors, this system allows production managers to orchestrate work orders across multiple machines (Work Centers), visualize real-time capacity, and seamlessly generate physical, millimeter-precise barcode labels for shop-floor tracking. 

## Distinctiveness and Complexity
This project strictly adheres to the CS50W final project requirements. I believe it thoroughly satisfies the distinctiveness and complexity constraints for the following reasons:

First, **Distinctiveness**: This application is entirely distinct from the projects developed during the course. It is absolutely not a social network, nor is it an e-commerce site. While it features a card-based interface, it transcends a standard "To-Do" app. It is a B2B (Business-to-Business) manufacturing execution system that handles real-world factory logic: tracking material numbers, shifting workloads across machine rows, managing deadlines, and exporting data directly to physical media (scannable labels). It solves a complex logistical problem rather than a social or commercial one.

Second, **Architectural and Backend Complexity**: The backend utilizes Django not just to serve static templates, but as a robust REST API provider. The database schema models a genuine factory floor: `Boards` contain `Columns` (manufacturing stages) and `Rows` (Work Centers/Machines). `Cards` (representing production work orders) are mapped to the specific intersections of these rows and columns. Moving a card updates foreign keys via asynchronous `PUT` requests (`/api/card/<id>/move`), ensuring the database state is constantly synchronized without ever reloading the browser page. Furthermore, the backend calculates real-time efficiency and capacity metrics aggregated from these cards to feed the analytics dashboard.

Third, **Frontend and JavaScript Complexity**: The core Matrix view abandons traditional Django template rendering (`{% for %}` loops) in favor of a fully decoupled, dynamic Vanilla JavaScript engine. When the page loads, JavaScript fetches the entire board state via JSON and dynamically constructs the complex HTML table structure in the DOM. I implemented a custom Drag-and-Drop functionality, instant client-side filtering (by text and priority) using data-attributes, and a sophisticated "Bulk Selection Mode". This state-machine logic hijacks default click events, transforming cards into toggleable hit-targets for rapid, touchscreen-friendly factory floor interactions, updating arrays and UI states completely on the client side.

Finally, **Physical Integration Complexity**: Web applications rarely interact strictly with physical dimensions. To bridge the digital-to-physical gap, I engineered a highly complex Bulk Printing module. It overrides default browser rendering behaviors using strict CSS `@page` media queries. It calculates physical dimensions in millimeters (`90mm x 55mm`), forces background color rendering, and injects the `Libre Barcode 39 Text` web font to generate dynamic, perfectly scaled, hardware-scanner-ready industrial labels that align flawlessly on standard A4 sticker sheets.

## Comprehensive Feature List
Beyond the core architecture, the application includes numerous technical micro-features designed for industrial use:

**1. Dynamic Matrix Configuration:**
* **Manual Stage & Machine Creation:** Users can dynamically add new Columns (Stages) and Rows (Machines) via JS prompts that trigger asynchronous POST requests, rebuilding the matrix instantly.
* **Multi-Machine Rows:** Users can group multiple Work Centers into a single row using the inline `+ Add` button. This updates the backend via a PUT request without disrupting the grid.

**2. Physical Barcode Printing Engine:**
* **Bulk Selection State Machine:** Clicking "Select Cards" alters the application state. It disables the card edit modals, changes the cursor, and turns cards into large hit-targets. 
* **A4 Industrial Print Layout:** Once selected, the system generates an isolated HTML/CSS environment in a new window, bypassing standard browser styles to print dense, scanner-readable 90x55mm labels grouped perfectly for A4 sticker rolls.
* **Single Card Printing:** Alternatively, users can print individual labels directly from the card edit modal.

**3. Real-Time Data Analytics Dashboard:**
* **KPI Tracking:** Calculates total active orders, delayed orders (comparing deadlines to the current date), and overall efficiency percentages on the backend.
* **Dynamic Capacity Bars:** Calculates the sum of required quantities per machine against machine capacity, rendering Bootstrap progress bars that visually warn of bottlenecks.
* **Chart.js Integration:** Renders an interactive bar chart for machine workload and a donut chart for priority distributions based on aggregated Django querysets.

**4. Data Ingestion & Security:**
* **Bulk CSV Data Import:** A robust engine allowing users to upload CSV files to automatically generate hundreds of production cards, machines, and stages in seconds, utilizing Django's `@transaction.atomic` to ensure database integrity.
* **Secure Board Deletion:** Complete workspaces can be deleted, but this critical action is protected by an asynchronous password verification system to prevent accidental data loss.

**5. Factory UX Micro-Interactions:**
* **System Announcements:** A real-time, global comment board on the index page allowing users to post asynchronous updates.
* **Instant Multi-Parameter Filtering:** A real-time search algorithm filters the matrix instantly based on text input (Order/Material Number) and dropdown selection (Priority) using DOM `data-*` attributes.
* **Live Preview Mechanism:** When creating or editing an order, an `oninput` event listener dynamically updates a visual replica of the physical card in the DOM.
* **Clipboard API Integration:** Cards feature dedicated UI copy buttons (`❐`) that write identifiers directly to the user's clipboard for fast data entry in other systems.
* **Dynamic Shift Management:** Toggleable shift columns (AM/PM/Night) can be activated to allocate human operators dynamically.
* **Automated Activity Logging:** The backend automatically tracks critical actions (like card movements or bulk CSV imports) and logs them into an Activity database table, visible on the dashboard.

## File Structure
Below is a detailed breakdown of the critical files and directories created for this application:

* `manage.py`: The core Django execution and management script.
* `requirements.txt`: Contains all necessary Python packages to run the application.
* `kanban/models.py`: Defines the relational database schema, including the `Board`, `Column`, `Row`, `Card`, `ActivityLog`, and `Announcement` models.
* `kanban/views.py`: The control center of the app. It contains standard Django views for HTML rendering, alongside the JSON-returning REST API functions (`@csrf_exempt` routes) that handle asynchronous CRUD operations, CSV parsing, and metric calculations.
* `kanban/urls.py`: Maps the URL routing, specifically separating standard web navigation from the internal `/api/` endpoints.
* `kanban/templates/kanban/layout.html`: The base HTML template utilizing Bootstrap 5 and defining global CSS variables.
* `kanban/templates/kanban/index.html`: The workspace manager featuring the asynchronous System Announcements engine.
* `kanban/templates/kanban/board.html`: The most complex frontend file. It contains the DOM containers for the Matrix and the extensive Vanilla JavaScript engine responsible for API fetching, Drag-and-Drop, filtering, the Bulk Selection state machine, and the physical print rendering logic.
* `kanban/templates/kanban/dashboard.html`: The analytics view utilizing `Chart.js` to render interactive capacity charts and efficiency KPIs.
* `kanban/templates/kanban/import.html`: The user interface for the Bulk CSV Data Import engine.

## How to Run the Application
Follow these steps to initialize and run the system locally:

1.  Navigate to the project's root directory (where `manage.py` is located).
2.  Install the necessary dependencies using pip:
    ```bash
    pip install -r requirements.txt
    ```
3.  Apply database migrations to initialize the SQLite database:
    ```bash
    python manage.py makemigrations
    python manage.py migrate
    ```
4.  Create a superuser to access the Django admin panel and the application.  
    ```bash
    python manage.py createsuperuser 
    ```
5.  Start the local development server:
    ```bash
    python manage.py runserver
    ```
6.  Open your browser and navigate to `http://127.0.0.1:8000`. 

## Additional Information
* **Mobile Responsiveness:** The application utilizes Bootstrap 5 grid systems to ensure the Dashboard and forms are fully responsive. Due to the inherent industrial nature of a multi-machine matrix, the `board.html` utilizes CSS flexbox and `overflow: auto` properties to create a secure, horizontal-scrolling environment on mobile devices, ensuring data is never squished or unreadable on small touchscreens.
* **Browser Requirements:** The barcode printing module relies on exact millimeter rendering. For the best physical print results, Chromium-based browsers (Chrome, Edge) are highly recommended.


## Author and Copyright
**Created by:** [Kolcsár Dávid József/ GitHub: Davenboi]  
**Contact:** [kolcsardavid@gmail.com vagy LinkedIn: www.linkedin.com/in/david-kolcsar-a1a337259]

&copy; 2026 [Kolcsár Dávid József]. All Rights Reserved.

This project was developed as the Capstone project for Harvard's CS50W (Web Programming with Python and JavaScript). The architecture, layout, and JavaScript logic contained within this repository are the intellectual property of the author. Unauthorized copying, distribution, or commercial use of this codebase is strictly prohibited without explicit written permission.