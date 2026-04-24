import asyncio
import csv
from playwright.async_api import async_playwright

async def get_site_fonts(page, url):
    """Navigates to URL and extracts all unique font-family names."""
    try:
        await page.goto(url, wait_until="networkidle", timeout=60000)
        fonts = await page.evaluate("""() => {
            const fontSet = new Set();
            document.querySelectorAll('*').forEach(el => {
                const style = window.getComputedStyle(el);
                const fontFamily = style.getPropertyValue('font-family');
                if (fontFamily) {
                    fontFamily.split(',').forEach(f => fontSet.add(f.trim().replace(/['"]/g, '')));
                }
            });
            return Array.from(fontSet);
        }""")
        return fonts
    except Exception as e:
        print(f"Error scanning {url}: {e}")
        return ["ERROR: Could not scan"]

async def main():
    input_file = 'websites.txt'
    output_file = 'font_audit_results.csv'
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        # Prepare the CSV file
        with open(output_file, mode='w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Website URL', 'Detected Fonts']) # Header

            # Read URLs from text file
            try:
                with open(input_file, 'r') as f_in:
                    urls = [line.strip() for line in f_in if line.strip()]
                
                for url in urls:
                    formatted_url = url if url.startswith('http') else 'https://' + url
                    print(f"Scanning: {formatted_url}...")
                    
                    found_fonts = await get_site_fonts(page, formatted_url)
                    
                    # Write to CSV: one row per website, fonts separated by semicolons
                    writer.writerow([formatted_url, " ; ".join(found_fonts)])
                
                print(f"\n✅ Audit Complete! Results saved to {output_file}")

            except FileNotFoundError:
                print(f"Error: '{input_file}' not found. Please create it first.")

        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
