# Script to convert a Twitter archive into Hugo posts

import argparse
import pathlib
import csv
import shutil

from modules.twitter import load_tweets, build_threads, build_post, debug_thread

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Converts a Twitter archive into Hugo posts")
    parser.add_argument("archive", type=pathlib.Path, help="Twitter archive directory")
    parser.add_argument("output", type=pathlib.Path, help="Output directory for generated files")
    parser.add_argument("--after", type=str, help="Include only tweets created after this date")
    parser.add_argument("--before", type=str, help="Include only tweets created before this date")
    parser.add_argument("--timezone", type=str, help="Specify local timezone for tweets")
    parser.add_argument("--author", type=str, help="Author metadata for markdown files")
    parser.add_argument("--tag", type=str, help="Tag metadata for markdown files")
    parser.add_argument("--unsafe", action=argparse.BooleanOptionalAction, help="Use HTML video tag, requires enabling `unsafe` in Hugo markup configuration")
    parser.add_argument("--username", type=str, help="Twitter username for links")
    parser.add_argument("--origin", type=str, help="Text for the link to the original tweet in each generated post")
    parser.add_argument("--csv", type=argparse.FileType("w"), help="CSV file output for debug")
    args = parser.parse_args()

    # Load tweets from the specified archive
    tweets = load_tweets(args.archive)
    print(f"{len(tweets)} tweets loaded")

    # Organize tweets into threads and replies with optional filters
    threads, replies_count = build_threads(tweets, after=args.after, before=args.before, timezone=args.timezone)
    print(f"{len(threads)} threads found")
    print(f"{replies_count} replies found")

    # Generate Hugo markdown files and copy media files from the archive
    args.output.mkdir(parents=True, exist_ok=True)
    for id in sorted(threads.keys(), reverse=True):
        t = threads[id]
        post, media = build_post(t, author=args.author, timezone=args.timezone, tag=args.tag, unsafe=args.unsafe, origin=args.origin, username=args.username)
        if media:
            # If media is present, create a directory to store media and markdown files
            post.extra["path"] = args.output / post.extra["id"]
            post.extra["path"].mkdir(parents=True, exist_ok=True)
            # Copy each media file to the output directory
            for m in media.keys():
                shutil.copy(args.archive / "data/tweets_media" / m, post.extra["path"] / media[m])
            post.filename = post.extra["path"] / "index.md"
        else:
            # Create a standalone markdown file if no media is present
            post.extra["path"] = args.output / f"{post.extra['id']}.md"
            post.filename = post.extra["path"]
        post.save()

    # Generate a CSV file if requested
    if args.csv:
        with args.csv as csv_file:
            csv_writer = csv.writer(csv_file)
            csv_writer.writerow(["id", "date", "time", "replies", "media", "link", "body"])
            for id in sorted(threads.keys(), reverse=True):
                t = threads[id]
                row = [
                    id,
                    t.created.strftime("%Y-%b-%d"),
                    t.created.strftime("%H:%M"),
                    len(t.replies),
                    len(t.media),
                    f"https://x.com/{args.username}/status/{t.id}",
                    debug_thread(t)
                ]
                csv_writer.writerow(row)
