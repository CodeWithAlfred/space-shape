export type Json =
  | string
  | number
  | boolean
  | null
  | { [key: string]: Json | undefined }
  | Json[]

export type Database = {
  // Allows to automatically instantiate createClient with right options
  // instead of createClient<Database, { PostgrestVersion: 'XX' }>(URL, KEY)
  __InternalSupabase: {
    PostgrestVersion: "14.18"
  }
  public: {
    Tables: {
      collections: {
        Row: {
          created_at: string
          description: string | null
          id: string
          is_public: boolean
          name: string
          owner_id: string
          slug: string
          updated_at: string
        }
        ComputedFields: never
        Insert: {
          created_at?: string
          description?: string | null
          id?: string
          is_public?: boolean
          name: string
          owner_id: string
          slug: string
          updated_at?: string
        }
        Update: {
          created_at?: string
          description?: string | null
          id?: string
          is_public?: boolean
          name?: string
          owner_id?: string
          slug?: string
          updated_at?: string
        }
        Relationships: []
      }
      contact_requests: {
        Row: {
          agent_email: string | null
          agent_name: string | null
          agent_slug: string | null
          body: string
          created_at: string
          id: string
          listing_id: string
          property_title: string | null
          requester_id: string
          status: string
        }
        ComputedFields: never
        Insert: {
          agent_email?: string | null
          agent_name?: string | null
          agent_slug?: string | null
          body: string
          created_at?: string
          id?: string
          listing_id: string
          property_title?: string | null
          requester_id: string
          status?: string
        }
        Update: {
          agent_email?: string | null
          agent_name?: string | null
          agent_slug?: string | null
          body?: string
          created_at?: string
          id?: string
          listing_id?: string
          property_title?: string | null
          requester_id?: string
          status?: string
        }
        Relationships: []
      }
      direct_messages: {
        Row: {
          body: string
          created_at: string
          id: string
          listing_id: string | null
          read_at: string | null
          recipient_id: string
          sender_id: string
        }
        ComputedFields: never
        Insert: {
          body: string
          created_at?: string
          id?: string
          listing_id?: string | null
          read_at?: string | null
          recipient_id: string
          sender_id: string
        }
        Update: {
          body?: string
          created_at?: string
          id?: string
          listing_id?: string | null
          read_at?: string | null
          recipient_id?: string
          sender_id?: string
        }
        Relationships: []
      }
      follows: {
        Row: {
          created_at: string
          followee_id: string
          follower_id: string
        }
        ComputedFields: never
        Insert: {
          created_at?: string
          followee_id: string
          follower_id: string
        }
        Update: {
          created_at?: string
          followee_id?: string
          follower_id?: string
        }
        Relationships: []
      }
      listing_comments: {
        Row: {
          author_id: string
          body: string
          created_at: string
          id: string
          listing_id: string
          parent_id: string | null
          updated_at: string
        }
        ComputedFields: never
        Insert: {
          author_id: string
          body: string
          created_at?: string
          id?: string
          listing_id: string
          parent_id?: string | null
          updated_at?: string
        }
        Update: {
          author_id?: string
          body?: string
          created_at?: string
          id?: string
          listing_id?: string
          parent_id?: string | null
          updated_at?: string
        }
        Relationships: [
          {
            foreignKeyName: "listing_comments_parent_id_fkey"
            columns: ["parent_id"]
            isOneToOne: false
            referencedRelation: "listing_comments"
            referencedColumns: ["id"]
          },
          {
            foreignKeyName: "listing_comments_parent_id_fkey"
            columns: ["parent_id"]
            isOneToOne: false
            referencedRelation: "public_listing_comments"
            referencedColumns: ["id"]
          },
        ]
      }
      listings: {
        Row: {
          amenities: string[]
          area_unit: string | null
          bathrooms: number | null
          bedrooms: number | null
          cover_url: string | null
          created_at: string
          currency: string
          description: string | null
          floor_area: number | null
          gallery_urls: string[]
          id: string
          listing_type: string
          location: string | null
          neighborhood: string | null
          owner_id: string
          price: number | null
          property_subtype: string | null
          property_type: string
          status: string
          subcounty: string | null
          title: string
          updated_at: string
        }
        ComputedFields: never
        Insert: {
          amenities?: string[]
          area_unit?: string | null
          bathrooms?: number | null
          bedrooms?: number | null
          cover_url?: string | null
          created_at?: string
          currency?: string
          description?: string | null
          floor_area?: number | null
          gallery_urls?: string[]
          id?: string
          listing_type?: string
          location?: string | null
          neighborhood?: string | null
          owner_id: string
          price?: number | null
          property_subtype?: string | null
          property_type: string
          status?: string
          subcounty?: string | null
          title: string
          updated_at?: string
        }
        Update: {
          amenities?: string[]
          area_unit?: string | null
          bathrooms?: number | null
          bedrooms?: number | null
          cover_url?: string | null
          created_at?: string
          currency?: string
          description?: string | null
          floor_area?: number | null
          gallery_urls?: string[]
          id?: string
          listing_type?: string
          location?: string | null
          neighborhood?: string | null
          owner_id?: string
          price?: number | null
          property_subtype?: string | null
          property_type?: string
          status?: string
          subcounty?: string | null
          title?: string
          updated_at?: string
        }
        Relationships: []
      }
      profiles: {
        Row: {
          agency_name: string | null
          agency_slug: string | null
          avatar_url: string | null
          bio: string | null
          career: string | null
          created_at: string
          full_name: string | null
          headline: string | null
          id: string
          interests: string[]
          location: string | null
          onboarded_at: string | null
          role: string | null
          updated_at: string
          username: string | null
          website: string | null
        }
        ComputedFields: never
        Insert: {
          agency_name?: string | null
          agency_slug?: string | null
          avatar_url?: string | null
          bio?: string | null
          career?: string | null
          created_at?: string
          full_name?: string | null
          headline?: string | null
          id: string
          interests?: string[]
          location?: string | null
          onboarded_at?: string | null
          role?: string | null
          updated_at?: string
          username?: string | null
          website?: string | null
        }
        Update: {
          agency_name?: string | null
          agency_slug?: string | null
          avatar_url?: string | null
          bio?: string | null
          career?: string | null
          created_at?: string
          full_name?: string | null
          headline?: string | null
          id?: string
          interests?: string[]
          location?: string | null
          onboarded_at?: string | null
          role?: string | null
          updated_at?: string
          username?: string | null
          website?: string | null
        }
        Relationships: []
      }
      saved_listings: {
        Row: {
          collection_id: string | null
          created_at: string
          id: string
          listing_id: string
          note: string | null
          user_id: string
        }
        ComputedFields: never
        Insert: {
          collection_id?: string | null
          created_at?: string
          id?: string
          listing_id: string
          note?: string | null
          user_id: string
        }
        Update: {
          collection_id?: string | null
          created_at?: string
          id?: string
          listing_id?: string
          note?: string | null
          user_id?: string
        }
        Relationships: [
          {
            foreignKeyName: "saved_listings_collection_id_fkey"
            columns: ["collection_id"]
            isOneToOne: false
            referencedRelation: "collections"
            referencedColumns: ["id"]
          },
        ]
      }
      viewings: {
        Row: {
          created_at: string
          id: string
          listing_id: string
          mode: string
          notes: string | null
          owner_id: string | null
          requester_id: string
          scheduled_at: string
          status: string
          updated_at: string
        }
        ComputedFields: never
        Insert: {
          created_at?: string
          id?: string
          listing_id: string
          mode?: string
          notes?: string | null
          owner_id?: string | null
          requester_id: string
          scheduled_at: string
          status?: string
          updated_at?: string
        }
        Update: {
          created_at?: string
          id?: string
          listing_id?: string
          mode?: string
          notes?: string | null
          owner_id?: string | null
          requester_id?: string
          scheduled_at?: string
          status?: string
          updated_at?: string
        }
        Relationships: []
      }
    }
    Views: {
      public_follows: {
        Row: {
          followee_id: string | null
          follower_id: string | null
        }
        ComputedFields: never
        Insert: {
          followee_id?: string | null
          follower_id?: string | null
        }
        Update: {
          followee_id?: string | null
          follower_id?: string | null
        }
        Relationships: []
      }
      public_listing_comments: {
        Row: {
          author_id: string | null
          body: string | null
          created_at: string | null
          id: string | null
          listing_id: string | null
          parent_id: string | null
        }
        ComputedFields: never
        Insert: {
          author_id?: string | null
          body?: string | null
          created_at?: string | null
          id?: string | null
          listing_id?: string | null
          parent_id?: string | null
        }
        Update: {
          author_id?: string | null
          body?: string | null
          created_at?: string | null
          id?: string | null
          listing_id?: string | null
          parent_id?: string | null
        }
        Relationships: [
          {
            foreignKeyName: "listing_comments_parent_id_fkey"
            columns: ["parent_id"]
            isOneToOne: false
            referencedRelation: "listing_comments"
            referencedColumns: ["id"]
          },
          {
            foreignKeyName: "listing_comments_parent_id_fkey"
            columns: ["parent_id"]
            isOneToOne: false
            referencedRelation: "public_listing_comments"
            referencedColumns: ["id"]
          },
        ]
      }
      public_profiles: {
        Row: {
          agency_name: string | null
          agency_slug: string | null
          avatar_url: string | null
          bio: string | null
          career: string | null
          full_name: string | null
          headline: string | null
          id: string | null
          location: string | null
          username: string | null
          website: string | null
        }
        ComputedFields: never
        Insert: {
          agency_name?: string | null
          agency_slug?: string | null
          avatar_url?: string | null
          bio?: string | null
          career?: string | null
          full_name?: string | null
          headline?: string | null
          id?: string | null
          location?: string | null
          username?: string | null
          website?: string | null
        }
        Update: {
          agency_name?: string | null
          agency_slug?: string | null
          avatar_url?: string | null
          bio?: string | null
          career?: string | null
          full_name?: string | null
          headline?: string | null
          id?: string | null
          location?: string | null
          username?: string | null
          website?: string | null
        }
        Relationships: []
      }
    }
    Functions: {
      [_ in never]: never
    }
    Enums: {
      [_ in never]: never
    }
    CompositeTypes: {
      [_ in never]: never
    }
  }
}

type DatabaseWithoutInternals = Omit<Database, "__InternalSupabase">

type DefaultSchema = DatabaseWithoutInternals[Extract<keyof Database, "public">]

export type Tables<
  DefaultSchemaTableNameOrOptions extends
    | keyof (DefaultSchema["Tables"] & DefaultSchema["Views"])
    | { schema: keyof DatabaseWithoutInternals },
  TableName extends (DefaultSchemaTableNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof (DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"] &
        DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Views"])
    : never) = never,
> = DefaultSchemaTableNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? (DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"] &
      DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Views"])[TableName] extends {
      Row: infer R
    }
    ? R
    : never
  : DefaultSchemaTableNameOrOptions extends keyof (DefaultSchema["Tables"] &
        DefaultSchema["Views"])
    ? (DefaultSchema["Tables"] &
        DefaultSchema["Views"])[DefaultSchemaTableNameOrOptions] extends {
        Row: infer R
      }
      ? R
      : never
    : never

export type TablesInsert<
  DefaultSchemaTableNameOrOptions extends
    | keyof DefaultSchema["Tables"]
    | { schema: keyof DatabaseWithoutInternals },
  TableName extends (DefaultSchemaTableNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"]
    : never) = never,
> = DefaultSchemaTableNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"][TableName] extends {
      Insert: infer I
    }
    ? I
    : never
  : DefaultSchemaTableNameOrOptions extends keyof DefaultSchema["Tables"]
    ? DefaultSchema["Tables"][DefaultSchemaTableNameOrOptions] extends {
        Insert: infer I
      }
      ? I
      : never
    : never

export type TablesUpdate<
  DefaultSchemaTableNameOrOptions extends
    | keyof DefaultSchema["Tables"]
    | { schema: keyof DatabaseWithoutInternals },
  TableName extends (DefaultSchemaTableNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"]
    : never) = never,
> = DefaultSchemaTableNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"][TableName] extends {
      Update: infer U
    }
    ? U
    : never
  : DefaultSchemaTableNameOrOptions extends keyof DefaultSchema["Tables"]
    ? DefaultSchema["Tables"][DefaultSchemaTableNameOrOptions] extends {
        Update: infer U
      }
      ? U
      : never
    : never

export type Enums<
  DefaultSchemaEnumNameOrOptions extends
    | keyof DefaultSchema["Enums"]
    | { schema: keyof DatabaseWithoutInternals },
  EnumName extends (DefaultSchemaEnumNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[DefaultSchemaEnumNameOrOptions["schema"]]["Enums"]
    : never) = never,
> = DefaultSchemaEnumNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? DatabaseWithoutInternals[DefaultSchemaEnumNameOrOptions["schema"]]["Enums"][EnumName]
  : DefaultSchemaEnumNameOrOptions extends keyof DefaultSchema["Enums"]
    ? DefaultSchema["Enums"][DefaultSchemaEnumNameOrOptions]
    : never

export type CompositeTypes<
  PublicCompositeTypeNameOrOptions extends
    | keyof DefaultSchema["CompositeTypes"]
    | { schema: keyof DatabaseWithoutInternals },
  CompositeTypeName extends (PublicCompositeTypeNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[PublicCompositeTypeNameOrOptions["schema"]]["CompositeTypes"]
    : never) = never,
> = PublicCompositeTypeNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? DatabaseWithoutInternals[PublicCompositeTypeNameOrOptions["schema"]]["CompositeTypes"][CompositeTypeName]
  : PublicCompositeTypeNameOrOptions extends keyof DefaultSchema["CompositeTypes"]
    ? DefaultSchema["CompositeTypes"][PublicCompositeTypeNameOrOptions]
    : never

export const Constants = {
  public: {
    Enums: {},
  },
} as const
