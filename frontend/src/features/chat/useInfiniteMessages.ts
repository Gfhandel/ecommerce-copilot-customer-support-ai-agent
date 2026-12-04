import { useEffect, useRef, useState, useCallback } from "react";
import { Message, Persona } from "@/lib/types";
import { fetchMessages } from "@/lib/api";

export function useInfiniteMessages(threadId: string, currentPersona: Persona) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [nextCursor, setNextCursor] = useState<string | null>(null);
  const [hasMore, setHasMore] = useState(false);
  const [isLoadingOlder, setIsLoadingOlder] = useState(false);

  const containerRef = useRef<HTMLDivElement | null>(null);
  const topSentinelRef = useRef<HTMLDivElement | null>(null);

  // Initial load
  const loadInitial = useCallback(async () => {
    try {
      const data = await fetchMessages(threadId, null, 30, currentPersona);
      setMessages(data.items);
      setNextCursor(data.next_cursor);
      setHasMore(data.has_more);

      // Scroll to bottom after initial load
      setTimeout(() => {
        if (containerRef.current) {
          containerRef.current.scrollTop = containerRef.current.scrollHeight;
        }
      }, 50);
    } catch (e) {
      console.error("Failed to load initial messages:", e);
    }
  }, [threadId, currentPersona]);

  useEffect(() => {
    loadInitial();
  }, [loadInitial]);

  // Load older messages on top scroll
  const loadOlder = useCallback(async () => {
    if (!hasMore || !nextCursor || isLoadingOlder) return;

    setIsLoadingOlder(true);
    const container = containerRef.current;
    const oldScrollHeight = container ? container.scrollHeight : 0;
    const oldScrollTop = container ? container.scrollTop : 0;

    try {
      const data = await fetchMessages(threadId, nextCursor, 30, currentPersona);
      setMessages((prev) => [...data.items, ...prev]);
      setNextCursor(data.next_cursor);
      setHasMore(data.has_more);

      // Preserve scroll position
      requestAnimationFrame(() => {
        if (container) {
          const newScrollHeight = container.scrollHeight;
          container.scrollTop = oldScrollTop + (newScrollHeight - oldScrollHeight);
        }
      });
    } catch (e) {
      console.error("Failed to fetch older messages:", e);
    } finally {
      setIsLoadingOlder(false);
    }
  }, [hasMore, nextCursor, isLoadingOlder, threadId, currentPersona]);

  // IntersectionObserver for top sentinel
  useEffect(() => {
    const sentinel = topSentinelRef.current;
    if (!sentinel) return;

    const observer = new IntersectionObserver(
      (entries) => {
        if (entries[0].isIntersecting && hasMore && !isLoadingOlder) {
          loadOlder();
        }
      },
      { threshold: 0.1 }
    );

    observer.observe(sentinel);
    return () => observer.disconnect();
  }, [loadOlder, hasMore, isLoadingOlder]);

  return {
    messages,
    setMessages,
    hasMore,
    isLoadingOlder,
    containerRef,
    topSentinelRef,
  };
}
