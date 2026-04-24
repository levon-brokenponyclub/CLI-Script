import asyncio
import csv
from urllib.parse import urlparse
from playwright.async_api import async_playwright

async def audit_site(page, url):
    print(f"Scanning: {url}...")
    results = {
        "url": url,
        "adobe_detected": "No",
        "self_hosted_detected": "No",
        "google_fonts_detected": "No",
        "detected_fonts": []
    }
    
    # Track network requests to find font files
    page_domain = urlparse(url).netloc
    
    def handle_request(request):
        req_url = request.url
        # Check for Adobe Typekit
        if "use.typekit.net" in req_url:
            results["adobe_detected"] = "Yes (Link Detected)"
        # Check for Google Fonts
        if "fonts.googleapis.com" in req_url or "fonts.gstatic.com" in req_url:
            results["google_fonts_detected"] = "Yes"
        # Check for Self-Hosted (font files coming from your own domain)
        if any(ext in req_url.lower() for ext in [".woff", ".woff2", ".ttf", ".otf"]):
            if page_domain in req_url:
                results["self_hosted_detected"] = "Yes (Local Files Found)"

    page.on("request", handle_request)

    try:
        await page.goto(url, wait_until="networkidle", timeout=60000)
        
        # Get the actual font-families used on the page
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
        results["detected_fonts"] = fonts
        
    except Exception as e:
        results["detected_fonts"] = [f"Error: {str(e)}"]

    return results

async def main():
    input_file = 'websites.txt'
    output_file = 'advanced_font_audit.csv'

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        with open(output_file, mode='w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Website URL', 'Adobe Typekit?', 'Self-Hosted?', 'Google Fonts?', 'All Detected Fonts'])

            try:
                with open(input_file, 'r') as f_in:
                    urls = [line.strip() for line in f_in if line.strip()]
                
                for url in urls:
                    formatted_url = url if url.startswith('http') else 'https://' + url
                    data = await audit_site(page, formatted_url)
                    writer.writerow([
                        data["url"], 
                        data["adobe_detected"], 
                        data["self_hosted_detected"], 
                        data["google_fonts_detected"], 
                        " ; ".join(data["detected_fonts"])
                    ])
                
                print(f"\n✅ Audit Complete! Results saved to {output_file}")

            except FileNotFoundError:
                print(f"Error: '{input_file}' not found.")

        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
