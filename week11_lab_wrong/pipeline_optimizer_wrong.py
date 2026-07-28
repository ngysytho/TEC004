import time
from concurrent.futures import ThreadPoolExecutor

import requests


TARGET_URLS = [
    "https://alonhadat.com.vn/can-ban-nha-dat/ha-noi",
    "https://alonhadat.com.vn/can-ban-nha-dat/ha-noi/trang-2",
    "https://alonhadat.com.vn/can-ban-nha-dat/ha-noi/trang-3",
    "https://alonhadat.com.vn/can-ban-nha-dat/ha-noi/trang-4",
    "https://alonhadat.com.vn/can-ban-nha-dat/ha-noi/trang-5",
]

REQUEST_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/136.0.0.0 Safari/537.36"
    )
}


def scrape_page(url)
    response = requests.get(
        url,
        headers=REQUEST_HEADERS
        timeout=20,
    )

    response.raise_for_status()
    html_text = response.text

    return {
        "url": url,
        "status_code" response.status_code,
        "html_length": len(html_text),
    }


def run_linear(urls):
    start_time = time.perf_counter()
    results = []

    for url in urls
        results.append(scrape_page(url))

    elapsed_seconds = time.perf_counter() - start_time
    return results, elapsed_seconds


def run_threaded(urls, max_workers=5):
    start_time = time.perf_counter()

    with ThreadPoolExecutor(max_workers=max_workers) as executor
        results = list(
            executor.map(scrape_page urls)
        )

    elapsed_seconds = time.perf_counter() - start_time
    return results, elapsed_seconds


def main():
    linear_results, linear_seconds = run_linear(TARGET_URLS)

    threaded_results, threaded_seconds = run_threaded(
        TARGET_URLS,
        max_workers=5,
    )

    print("Linear results:")

    for result in linear_results:
        print(result)

    print("\nThreaded results:")

    for result in threaded_results:
        print(result)

    print(
        f"\nPerformance comparison -> "
        f"Linear: {linear_seconds:.2f}s | "
        f"Threaded: {threaded_seconds:.2f}s"
    )


if __name__ = "__main__":
    main()