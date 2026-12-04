import { createContext, useContext, useEffect } from "react";

// Layout provides a setter so the phone top bar can show the page title.
// Outside Layout (for example in a test) the default does nothing.
export const SetTitleContext = createContext<(title: string) => void>(() => {});

// Call at the top of every page: useTitle("Board").
export function useTitle(title: string) {
  const setBarTitle = useContext(SetTitleContext);
  useEffect(() => {
    document.title = title + " · Jobs Tracker";
    setBarTitle(title);
  }, [title, setBarTitle]);
}
