// Offline dependency scheduler using Temporal's collection package.
package main

import (
	"encoding/json"
	"fmt"
	"local/forge/collection"
	"os"
)

type Task struct {
	Name     string
	After    []string
	Priority int
}

func main() {
	var tasks []Task
	if err := json.NewDecoder(os.Stdin).Decode(&tasks); err != nil {
		panic(err)
	}
	pending := map[string]Task{}
	for _, t := range tasks {
		if _, ok := pending[t.Name]; ok || t.Name == "" {
			panic("invalid stage")
		}
		pending[t.Name] = t
	}
	q := collection.NewPriorityQueue(func(a, b Task) bool {
		if a.Priority == b.Priority {
			return a.Name < b.Name
		}
		return a.Priority > b.Priority
	})
	var result []string
	done := map[string]bool{}
	for len(result) < len(tasks) {
		for name, t := range pending {
			ready := true
			for _, d := range t.After {
				if !done[d] {
					ready = false
					break
				}
			}
			if ready {
				q.Add(t)
				delete(pending, name)
			}
		}
		if q.IsEmpty() {
			panic("cycle or unknown input")
		}
		current := q.Remove()
		result = append(result, current.Name)
		done[current.Name] = true
	}
	encoded, _ := json.Marshal(result)
	fmt.Println(string(encoded))
}
