import { useQuery } from '@tanstack/react-query';
import { mockPatients } from '../utils/mockData';

export function usePatients() {
  return useQuery({
    queryKey: ['patients'],
    queryFn: async () => {
      // Simulate API delay
      await new Promise(resolve => setTimeout(resolve, 500));
      return mockPatients;
    }
  });
}

export function usePatient(id: string | undefined) {
  return useQuery({
    queryKey: ['patient', id],
    queryFn: async () => {
      if (!id) return null;
      await new Promise(resolve => setTimeout(resolve, 300));
      return mockPatients.find(p => p.id === id) || null;
    },
    enabled: !!id
  });
}
